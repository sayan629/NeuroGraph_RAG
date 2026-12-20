import ast
import hashlib
import json
from pathlib import Path
from typing import cast
from uuid import uuid4

import httpx
import pytest

from app.db.vector_store import VectorUnavailable
from app.services import dataset_import
from app.services.musique_preparation import _paragraph_identity


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _fixture(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    text: str = "Cafe\u0301 🧠\r\nsection\u2028boundary " + "word " * 240,
):
    monkeypatch.setattr(dataset_import, "EXPECTED_PARAGRAPH_COUNT", 1)
    input_dir = tmp_path / "prepared"
    (input_dir / "manifests").mkdir(parents=True)
    (input_dir / "paragraphs").mkdir()
    source = tmp_path / "musique_ans_v1.0_dev.jsonl"
    question_ids = [f"q-{index:02d}" for index in range(20)]
    text_hash = _sha(text.encode("utf-8"))
    title = "Synthetic Title"
    paragraph_id = _paragraph_identity("v1.0", "dev", title, text_hash)
    source_rows = [
        {
            "id": question_id,
            "answerable": True,
            "question": "QUESTION_EVAL_ONLY",
            "answer": "ANSWER_EVAL_ONLY",
            "paragraphs": [
                {
                    "idx": index,
                    "title": title,
                    "paragraph_text": text,
                    "is_supporting": index % 2 == 0,
                }
            ],
        }
        for index, question_id in enumerate(question_ids)
    ]
    source.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in source_rows),
        encoding="utf-8",
    )
    source_hash = _sha(source.read_bytes())
    paragraph = {
        "source_paragraph_id": paragraph_id,
        "dataset": "musique-ans",
        "dataset_version": "v1.0",
        "split": "dev",
        "title": title,
        "original_text": text,
        "content_sha256": text_hash,
        "source_dataset_sha256": source_hash,
        "start_offset": 0,
        "end_offset": len(text),
        "offset_unit": "Python Unicode code points in exact unmodified paragraph_text",
        "occurrences": [
            {
                "question_id": question_id,
                "source_record_sha256": _sha(question_id.encode()),
                "original_paragraph_index": index,
                "is_supporting": index % 2 == 0,
            }
            for index, question_id in enumerate(question_ids)
        ],
    }
    import_row = {
        "schema_version": "neurograph-paragraph-import-v1",
        "source_paragraph_id": paragraph_id,
        "document_title": title,
        "exact_original_text": text,
        "dataset_provenance": {
            "dataset": "musique-ans",
            "dataset_version": "v1.0",
            "split": "dev",
            "source_dataset_sha256": source_hash,
        },
        "question_references": [
            {"question_id": question_id, "original_paragraph_index": index}
            for index, question_id in enumerate(question_ids)
        ],
        # Existing Phase 9.1 exports carry these evaluator fields. They are purposely ignored.
        "supporting_question_references": [
            {
                "question_id": question_ids[0],
                "original_paragraph_index": 0,
                "evaluation_only_marker": "DO_NOT_PERSIST",
            }
        ],
        "non_supporting_question_references": [],
        "source_record_sha256s": [_sha(b"record")],
        "content_sha256": text_hash,
        "original_offsets": {
            "start": 0,
            "end": len(text),
            "unit": "Python Unicode code points",
        },
        "neurograph_ids": {"document_id": None},
    }
    (input_dir / "paragraphs" / "paragraphs.jsonl").write_text(
        json.dumps(paragraph, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (input_dir / "import_manifest.jsonl").write_text(
        json.dumps(import_row, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    metadata = {
        "schema_version": "musique-sample-metadata-v1",
        "dataset": "musique-ans",
        "dataset_version": "v1.0",
        "split": "dev",
        "source_sha256": source_hash,
        "sample_size": len(question_ids),
        "selection_policy": "sha256-rank-v1",
        "sample_manifest": "manifests/dev_smoke_20.jsonl",
        "selected_question_ids": question_ids,
    }
    (input_dir / "manifests" / "dev_smoke_20.metadata.json").write_text(
        json.dumps(metadata), encoding="utf-8"
    )
    (input_dir / "manifests" / "dev_smoke_20.jsonl").write_text(
        "".join(
            json.dumps(
                {
                    "manifest_schema_version": "musique-question-sample-v1",
                    "dataset": "musique-ans",
                    "dataset_version": "v1.0",
                    "split": "dev",
                    "source_dataset_sha256": source_hash,
                    "selection_rank": rank,
                    "example": {
                        "id": question_id,
                        "question": "QUESTION_EVAL_ONLY",
                        "answer": "ANSWER_EVAL_ONLY",
                    },
                }
            )
            + "\n"
            for rank, question_id in enumerate(question_ids, start=1)
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(dataset_import, "EXPECTED_SOURCE_SHA256", source_hash)
    return input_dir, source, paragraph_id, text


def test_plan_preserves_text_spans_and_discards_evaluation_fields(tmp_path, monkeypatch):
    input_dir, source, paragraph_id, original = _fixture(tmp_path, monkeypatch)
    plan = dataset_import.build_import_plan(
        input_dir, cohort="musique-ans-v1-0-dev-smoke20", source_path=source
    )
    assert len(plan.paragraphs) == 1
    item = plan.paragraphs[0]
    assert item.paragraph.source_paragraph_id == paragraph_id
    assert item.paragraph.text == original
    assert item.paragraph.content_sha256 == _sha(original.encode("utf-8"))
    assert len(item.paragraph.occurrences) == 20
    assert plan.chunk_count > 1
    assert all(chunk.source_group == plan.source_group for chunk in item.chunks)
    for chunk in item.chunks:
        source_span = chunk.sources[0]
        assert (
            original[source_span.source_start_offset : source_span.source_end_offset]
            == source_span.original_text
        )
    assert not hasattr(item.paragraph, "supporting_question_references")
    assert not hasattr(item.paragraph.occurrences[0], "is_supporting")

    report_path = dataset_import.write_audit_artifacts(plan, uuid4(), tmp_path / "report")
    contents = "\n".join(path.read_text(encoding="utf-8") for path in report_path.parent.iterdir())
    assert "DO_NOT_PERSIST" not in contents
    assert "is_supporting" not in contents
    assert "supporting_question_references" not in contents
    assert "QUESTION_EVAL_ONLY" not in contents
    assert "ANSWER_EVAL_ONLY" not in contents
    canonical_rows = [
        json.loads(line)
        for line in report_path.with_name(
            f"{report_path.stem.removesuffix('.report')}.canonical-map.jsonl"
        )
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert canonical_rows[0]["snapshot_revision"] is None
    assert canonical_rows[0]["document_revision_key"] is None


def test_jsonl_rejects_duplicate_object_keys(tmp_path):
    path = tmp_path / "duplicate.jsonl"
    path.write_text('{"source_paragraph_id":"a","source_paragraph_id":"b"}\n', encoding="utf-8")
    with pytest.raises(dataset_import.DatasetImportError):
        dataset_import._jsonl(path)


def test_plan_rejects_changed_paragraph_text_hash(tmp_path, monkeypatch):
    input_dir, source, _, _ = _fixture(tmp_path, monkeypatch)
    import_path = input_dir / "import_manifest.jsonl"
    row = json.loads(import_path.read_text(encoding="utf-8"))
    row["exact_original_text"] += "tampered"
    import_path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(dataset_import.DatasetImportError, match="text/title differs"):
        dataset_import.build_import_plan(
            input_dir, cohort="musique-ans-v1-0-dev-smoke20", source_path=source
        )


def test_plan_rejects_source_file_hash_mismatch(tmp_path, monkeypatch):
    input_dir, source, _, _ = _fixture(tmp_path, monkeypatch)
    source.write_text(source.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(dataset_import.DatasetImportError, match="source checksum"):
        dataset_import.build_import_plan(
            input_dir, cohort="musique-ans-v1-0-dev-smoke20", source_path=source
        )


def test_plan_rejects_unexpected_import_field(tmp_path, monkeypatch):
    input_dir, source, _, _ = _fixture(tmp_path, monkeypatch)
    import_path = input_dir / "import_manifest.jsonl"
    row = json.loads(import_path.read_text(encoding="utf-8"))
    row["answers"] = ["label leak"]
    import_path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(dataset_import.DatasetImportError, match="unexpected fields"):
        dataset_import.build_import_plan(
            input_dir, cohort="musique-ans-v1-0-dev-smoke20", source_path=source
        )


def test_missing_source_is_rejected_before_planning(tmp_path, monkeypatch):
    input_dir, source, _, _ = _fixture(tmp_path, monkeypatch)
    source.unlink()
    with pytest.raises(dataset_import.DatasetImportError):
        dataset_import.build_import_plan(
            input_dir, cohort="musique-ans-v1-0-dev-smoke20", source_path=source
        )


def test_qdrant_retry_reconciles_exact_payload_without_evaluation_fields(tmp_path, monkeypatch):
    input_dir, source, _, _ = _fixture(tmp_path, monkeypatch)
    plan = dataset_import.build_import_plan(
        input_dir, cohort="musique-ans-v1-0-dev-smoke20", source_path=source
    )

    class Response:
        status_code = 200

        def __init__(self, result):
            self.result = result

        def raise_for_status(self):
            return None

        def json(self):
            return {"status": "ok", "result": self.result}

    class Client:
        def __init__(self):
            self.points = {}
            self.fail_once = True

        def request(self, method, path, json=None):
            if method == "GET" and path.startswith("/collections/"):
                return Response(
                    {
                        "config": {
                            "params": {"vectors": {"size": 2, "distance": "Cosine"}},
                            "metadata": embedding.config.identity(),
                        }
                    }
                )
            if method == "POST" and path.endswith("/points"):
                return Response(
                    [
                        {"id": point_id, "payload": self.points[point_id]["payload"]}
                        for point_id in json["ids"]
                        if point_id in self.points
                    ]
                )
            if method == "PUT" and "/points?wait=true" in path:
                if self.fail_once:
                    self.fail_once = False
                    import httpx

                    raise httpx.ConnectError("temporary test fault")
                for point in json["points"]:
                    self.points[point["id"]] = point
                return Response({"status": "completed"})
            raise AssertionError((method, path))

    class Embedding:
        from app.services.embeddings import EmbeddingConfig

        config = EmbeddingConfig(dimension=2)

        def __init__(self):
            self.calls = 0

        def embed_documents(self, texts):
            self.calls += 1
            return [[0.0, 1.0] for _ in texts]

    embedding = Embedding()
    client = Client()
    with pytest.raises(VectorUnavailable, match="Qdrant operation failed"):
        dataset_import.index_qdrant(plan, client, embedding)
    count = dataset_import.index_qdrant(plan, client, embedding)
    assert count == plan.chunk_count
    assert len(client.points) == plan.chunk_count
    assert embedding.calls == 2
    assert all(
        not ({"answer", "supporting", "is_supporting", "question"} & point["payload"].keys())
        for point in client.points.values()
    )
    first_retry_point_ids = set(client.points)
    assert len(first_retry_point_ids) == count
    assert dataset_import.index_qdrant(plan, client, embedding) == count
    assert set(client.points) == first_retry_point_ids
    assert embedding.calls == 2


def test_importer_lifecycle_has_no_publish_or_phase6_side_effect():
    source = Path(dataset_import.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    stage = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "stage_postgres"
    )
    called = {
        node.func.id
        for node in ast.walk(stage)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "publish_snapshot" not in called
    assert "verify_phase6" not in called
    assert "GraphProjectionStore" not in called


def test_cohort_identity_constraint_is_present():
    from app.models.dataset_imports import dataset_import_jobs

    constraints = {constraint.name for constraint in dataset_import_jobs.constraints}
    assert "uq_dataset_import_cohort" in constraints


def test_qdrant_document_withdrawal_cleans_every_neurograph_collection(
    monkeypatch: pytest.MonkeyPatch,
):
    from app.db.vector_store import QdrantStore
    from app.services.embeddings import EmbeddingConfig

    store = QdrantStore(client=cast(httpx.Client, object()), config=EmbeddingConfig(dimension=2))
    calls = []

    def fake_call(method, path, *, body=None, missing=False):
        calls.append((method, path, body))
        if path == "/collections":
            return {
                "collections": [
                    {"name": "neurograph_chunks_a"},
                    {"name": "neurograph_chunks_b"},
                    {"name": "unrelated"},
                ]
            }
        return {"status": "completed"}

    monkeypatch.setattr(store, "_call", fake_call)
    document_id = uuid4()
    store.delete_document(document_id)
    deletion_calls = [call for call in calls if call[0] == "POST"]
    assert [call[1] for call in deletion_calls] == [
        "/collections/neurograph_chunks_a/points/delete?wait=true",
        "/collections/neurograph_chunks_b/points/delete?wait=true",
    ]
    assert all(
        call[2]["filter"]["must"][0]["key"] == "document_id"
        and call[2]["filter"]["must"][0]["match"]["value"] == str(document_id)
        for call in deletion_calls
    )
