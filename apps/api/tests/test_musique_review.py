import json
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import musique_review as cli

    source = "e\u0301🙂\r\nExact"
    root = tmp_path / "inputs"
    root.mkdir()
    (root / "fixture").write_bytes(b"fixture")
    seed = tmp_path / "seed"
    seed.mkdir()
    for name in cli.SEED:
        (seed / name).write_text("{}", encoding="utf-8")
    cli.pilot.write(
        seed / "input_hashes.json", {"fixture": cli.pilot.sha(b"fixture")}, replace=True
    )
    paragraphs = {
        "p": {
            "original_text": source,
            "content_sha256": cli.pilot.sha(source.encode()),
            "source_dataset_sha256": cli.pilot.SOURCE_SHA,
        }
    }
    monkeypatch.setattr(cli.pilot, "ROOT", root)
    monkeypatch.setattr(cli.pilot, "WORK", seed)
    monkeypatch.setattr(cli.pilot, "INPUTS", ("fixture",))
    monkeypatch.setattr(
        cli.pilot, "inputs", lambda: ({"q": "Question?"}, paragraphs, {"q": [(0, "p")]})
    )
    return cli, source


def setup_workspace(cli, path, name):
    cli.create(
        path, [cli.pilot.Reviewer(reviewer_id=name, guideline_version="v1", role="annotator")]
    )
    return path


def payload(excerpt):
    return {
        "kind": "span",
        "question_id": "q",
        "paragraph_id": "p",
        "claim_key": "fixture",
        "reasoning_step": "fixture",
        "classification": "UNCERTAIN",
        "excerpt": excerpt,
    }


def test_save_load_duplicate_and_progress(pilot, tmp_path):
    cli, source = pilot
    work = setup_workspace(cli, tmp_path / "review", "r1")
    data = payload(cli.exact_excerpt(source, 1, 5))
    data["annotation_id"] = str(uuid4())
    key = cli.save(work, "r1", data)
    saved = cli.records(work)[key]
    assert saved.excerpt.quote == "\u0301🙂\r\n"
    assert saved.status == "draft"
    assert cli.pilot.validate(work)["valid"]
    with pytest.raises(ValueError, match="Duplicate"):
        cli.save(work, "r1", data)
    assert len(cli.records(work)) == 1
    assert cli.progress({"q": ""}, {"p": {}}, [saved])["questions"]["unstarted"] == ["q"]


def test_rejects_provenance_and_offsets_before_write(pilot, tmp_path):
    cli, source = pilot
    work = setup_workspace(cli, tmp_path / "review", "r1")
    exact = payload(cli.exact_excerpt(source, 0, 3))
    with pytest.raises(ValueError, match="provenance"):
        cli.save(work, "r1", exact | {"provenance": {}})
    with pytest.raises(ValueError, match="quote differs"):
        cli.save(work, "r1", exact | {"excerpt": {"start": 0, "end": 3, "quote": "wrong"}})
    with pytest.raises(ValueError, match="invalid original offsets"):
        cli.save(work, "r1", exact | {"excerpt": {"start": 0, "end": 999, "quote": "wrong"}})
    with pytest.raises(ValueError, match="half-open"):
        cli.exact_excerpt(source, 3, 3)
    assert not cli.records(work)


def test_independent_merge_and_review(pilot, tmp_path):
    cli, source = pilot
    a = setup_workspace(cli, tmp_path / "a", "r1")
    b = setup_workspace(cli, tmp_path / "b", "r2")
    data = payload(cli.exact_excerpt(source, 0, 3))
    first = cli.save(a, "r1", data)
    with pytest.raises(ValueError, match="Register"):
        cli.save(b, "r1", data)
    second = cli.save(b, "r2", data)
    merged = tmp_path / "merged"
    cli.merge(merged, [a, b])
    assert set(cli.records(merged)) == {first, second}
    with pytest.raises(ValueError, match="own record"):
        cli.save(merged, "r1", str(first), decision="accept", notes="fixture", status="approved")
    cli.save(merged, "r2", str(first), decision="accept", notes="fixture", status="approved")
    assert cli.records(merged)[first].status == "approved"
    assert cli.records(a)[first].status == "draft"
    assert set(cli.records(b)) == {second}
    with pytest.raises(ValueError, match="Duplicate"):
        cli.merge(tmp_path / "duplicate", [a, a])


def test_validator_accepts_windows_bom(pilot, tmp_path):
    cli, _ = pilot
    work = setup_workspace(cli, tmp_path / "review", "r1")
    path = work / "reviewers.json"
    path.write_text(
        json.dumps([r.model_dump() for r in cli.reviewers(work).values()]), encoding="utf-8-sig"
    )
    assert cli.pilot.validate(work)["valid"]


def test_adjudication_requires_final_member_statuses(pilot, tmp_path):
    cli, source = pilot
    work = tmp_path / "adjudication"
    cli.create(
        work,
        [
            cli.pilot.Reviewer(reviewer_id=name, guideline_version="v1", role=role)
            for name, role in (("a", "annotator"), ("b", "annotator"), ("c", "adjudicator"))
        ],
    )
    data = payload(cli.exact_excerpt(source, 0, 3))
    first = str(cli.save(work, "a", data))
    second = str(cli.save(work, "b", data))
    resolution = str(
        cli.save(
            work,
            "c",
            {
                "kind": "disagreement",
                "question_id": "q",
                "paragraph_id": "p",
                "record_ids": [first, second],
                "retained_ids": [first],
                "resolution": "fixture",
            },
        )
    )
    with pytest.raises(ValueError, match="final record decisions differ"):
        cli.save(work, "a", resolution, decision="accept", notes="fixture", status="approved")
    cli.save(work, "c", first, decision="accept", notes="fixture", status="approved")
    cli.save(work, "c", second, decision="reject", notes="fixture", status="rejected")
    cli.save(work, "a", resolution, decision="accept", notes="fixture", status="approved")
    assert cli.pilot.validate(work)["valid"]
