"""Synthetic tests for local MuSiQue preparation; no real dataset is used."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services.musique_preparation import (
    DatasetPreparationError,
    inspect_dataset,
    prepare_dataset,
    verify_prepared_output,
)


def _example(example_id: str, paragraph_text: str = "Café and 😀.") -> dict[str, object]:
    return {
        "id": example_id,
        "question": f"Question {example_id}?",
        "question_decomposition": [{"question": "Synthetic step", "paragraph_support_idx": 0}],
        "answerable": True,
        "answer": "Synthetic answer",
        "answer_aliases": ["Synthetic answer"],
        "paragraphs": [
            {
                "idx": 0,
                "title": "Synthetic title",
                "paragraph_text": paragraph_text,
                "is_supporting": True,
            },
            {
                "idx": 1,
                "title": f"Distractor {example_id}",
                "paragraph_text": "Distractor text.",
                "is_supporting": False,
            },
        ],
    }


def _write_jsonl(path: Path, records: list[object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
        encoding="utf-8",
    )


def _manifest_ids(path: Path) -> list[str]:
    return [
        json.loads(line)["example"]["id"] for line in path.read_text(encoding="utf-8").splitlines()
    ]


def test_inspection_reports_malformed_missing_duplicate_and_unanswerable(tmp_path: Path) -> None:
    source = tmp_path / "toy_dev.jsonl"
    rows: list[object] = [
        _example("same"),
        _example("same"),
        {
            **_example("no-support"),
            "paragraphs": [
                {
                    "idx": 0,
                    "title": "Only distractor",
                    "paragraph_text": "Text",
                    "is_supporting": False,
                }
            ],
        },
        {**_example("unanswerable"), "answerable": False},
        {"id": "missing-fields"},
    ]
    _write_jsonl(source, rows)
    with source.open("a", encoding="utf-8") as stream:
        stream.write("{broken json\n")

    result = inspect_dataset(source, dataset_version="synthetic-v1")

    assert result.report["duplicate_question_ids"] == ["same"]
    assert result.report["missing_supporting_evidence_records"] == 1
    assert result.report["unanswerable_records"] == 1
    assert result.report["malformed_json_lines"] == 1
    assert result.report["invalid_record_count"] == 3
    assert [row["id"] for row in result.eligible] == []


def test_deterministic_sample_smoke_and_verifiable_unicode_provenance(tmp_path: Path) -> None:
    source = tmp_path / "musique_dev.jsonl"
    _write_jsonl(source, [_example(f"q-{index:02d}") for index in range(25)])
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"

    first = prepare_dataset(source, first_dir, sample_size=20, seed=19, dataset_version="v1.0")
    second = prepare_dataset(source, second_dir, sample_size=20, seed=19, dataset_version="v1.0")

    full_ids = _manifest_ids(first["full_manifest"])
    assert full_ids == _manifest_ids(second["full_manifest"])
    assert _manifest_ids(first["smoke_manifest"]) == full_ids[:20]
    paragraph_rows = [
        json.loads(line)
        for line in first["paragraph_manifest"].read_text(encoding="utf-8").splitlines()
    ]
    supporting = next(row for row in paragraph_rows if row["title"] == "Synthetic title")
    assert supporting["start_offset"] == 0
    assert supporting["end_offset"] == len("Café and 😀.")
    assert len(supporting["occurrences"]) == 20
    second_paragraphs = [
        json.loads(line)
        for line in second["paragraph_manifest"].read_text(encoding="utf-8").splitlines()
    ]
    second_supporting = next(row for row in second_paragraphs if row["title"] == "Synthetic title")
    assert supporting["source_paragraph_id"] == second_supporting["source_paragraph_id"]
    assert supporting["occurrences"][0]["is_supporting"] is True
    assert (
        json.loads(first["full_manifest"].read_text(encoding="utf-8").splitlines()[0])["example"][
            "paragraphs"
        ][0]["is_supporting"]
        is True
    )
    assert verify_prepared_output(source, first_dir)["status"] == "verified"

    import_manifest = first["import_manifest"]
    record = json.loads(import_manifest.read_text(encoding="utf-8").splitlines()[0])
    assert record["neurograph_ids"]["document_id"] is None
    assert record["neurograph_ids"]["canonical_source_span_ids"] == []


def test_duplicate_ids_are_not_reintroduced_to_eligible_records(tmp_path: Path) -> None:
    source = tmp_path / "toy_dev.jsonl"
    _write_jsonl(source, [_example("duplicate"), _example("duplicate"), _example("unique")])

    result = inspect_dataset(source)

    assert [row["id"] for row in result.eligible] == ["unique"]


def test_rejects_non_development_and_cross_split_ids(tmp_path: Path) -> None:
    train = tmp_path / "train.jsonl"
    _write_jsonl(train, [_example("q")])
    with pytest.raises(DatasetPreparationError, match="train/test"):
        inspect_dataset(train)

    source = tmp_path / "toy_dev.jsonl"
    _write_jsonl(source, [_example("q")])
    forbidden = tmp_path / "excluded_ids.txt"
    forbidden.write_text("q\n", encoding="utf-8")
    result = inspect_dataset(source, forbidden_ids_path=forbidden)
    assert result.report["eligible_answerable_unique_records"] == 0
    assert result.report["forbidden_split_ids"] == ["q"]


def test_verify_detects_source_mutation_and_output_refuses_overwrite(tmp_path: Path) -> None:
    source = tmp_path / "toy_dev.jsonl"
    _write_jsonl(source, [_example(f"q-{index}") for index in range(20)])
    output = tmp_path / "out"
    prepare_dataset(source, output, sample_size=20)
    with source.open("a", encoding="utf-8") as stream:
        stream.write("\n")
    with pytest.raises(DatasetPreparationError, match="checksum"):
        verify_prepared_output(source, output)
    with pytest.raises(DatasetPreparationError, match="overwrite"):
        prepare_dataset(source, output, sample_size=20)
