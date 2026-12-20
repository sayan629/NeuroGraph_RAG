"""Prepare auditable, local-only MuSiQue development manifests.

The official examples and labels remain nested unchanged in question manifests. Paragraph IDs
identify exact (dataset, release, split, title, text-digest) content; question occurrences retain
the original paragraph index and support label independently.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PREPARATION_VERSION = "phase9-musique-preparation-v1"
DATASET_NAME = "musique-ans"
SPLIT = "dev"
REQUIRED_FIELDS = (
    "id",
    "question",
    "answer",
    "answer_aliases",
    "answerable",
    "paragraphs",
)
DEV_NAME = re.compile(r"(?:^|[_\-.])dev(?:[_\-.]|$)", re.IGNORECASE)
TRAIN_TEST_NAME = re.compile(r"(?:^|[_\-.])(?:train|test)(?:[_\-.]|$)", re.IGNORECASE)


class DatasetPreparationError(ValueError):
    """Input data or output state is unsafe for deterministic preparation."""


@dataclass(frozen=True)
class Inspection:
    source_path: Path
    source_sha256: str
    dataset_version: str
    split: str
    records: tuple[dict[str, Any], ...]
    eligible: tuple[dict[str, Any], ...]
    paragraph_counts: dict[int, int]
    report: dict[str, Any]
    forbidden_ids_sha256: str | None


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _canonical_digest(value: Any) -> str:
    return sha256_bytes(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def _read_forbidden_ids(path: Path | None) -> tuple[set[str], str | None]:
    if path is None:
        return set(), None
    raw = path.read_bytes()
    ids: set[str] = set()
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), start=1):
        value = line.strip()
        if not value:
            continue
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError:
            decoded = value
        if isinstance(decoded, dict):
            decoded = decoded.get("id")
        if not isinstance(decoded, (str, int)) or isinstance(decoded, bool):
            raise DatasetPreparationError(f"Invalid forbidden ID at line {line_number}")
        ids.add(str(decoded))
    return ids, sha256_bytes(raw)


def _source_split_check(path: Path, *, assert_dev: bool) -> str:
    name = path.name
    if TRAIN_TEST_NAME.search(name):
        raise DatasetPreparationError(
            f"Input filename indicates train/test, not development data: {name}"
        )
    if DEV_NAME.search(name):
        return "filename_dev_marker"
    if assert_dev:
        return "caller_asserted_dev_split"
    raise DatasetPreparationError(
        "Cannot establish a development split from this filename. Use a name containing 'dev' "
        "or pass --assert-dev-split after confirming the local file source."
    )


def _validate_record(row: Any) -> tuple[str | None, list[str], list[dict[str, Any]], int, int]:
    """Return stable ID, errors, valid paragraph records, support count, decomposition steps."""
    if not isinstance(row, dict):
        return None, ["record_not_object"], [], 0, 0
    errors: list[str] = []
    missing = [field for field in REQUIRED_FIELDS if field not in row]
    errors.extend(f"missing:{field}" for field in missing)
    raw_id = row.get("id")
    example_id = (
        str(raw_id)
        if isinstance(raw_id, (str, int)) and not isinstance(raw_id, bool) and str(raw_id).strip()
        else None
    )
    if example_id is None and "id" not in missing:
        errors.append("invalid:id")
    if not isinstance(row.get("question"), str) or not row.get("question", "").strip():
        if "question" not in missing:
            errors.append("invalid:question")
    if not isinstance(row.get("answer"), str) or not row.get("answer", "").strip():
        if "answer" not in missing:
            errors.append("invalid:answer")
    aliases = row.get("answer_aliases")
    if not isinstance(aliases, list) or any(not isinstance(item, str) for item in aliases):
        if "answer_aliases" not in missing:
            errors.append("invalid:answer_aliases")
    if not isinstance(row.get("answerable"), bool) and "answerable" not in missing:
        errors.append("invalid:answerable")

    decomposition = row.get("question_decomposition")
    decomposition_steps = len(decomposition) if isinstance(decomposition, list) else 0
    if "question_decomposition" in row and not isinstance(decomposition, list):
        errors.append("invalid:question_decomposition")

    raw_paragraphs = row.get("paragraphs")
    paragraphs: list[dict[str, Any]] = []
    support_count = 0
    if not isinstance(raw_paragraphs, list):
        if "paragraphs" not in missing:
            errors.append("invalid:paragraphs")
    else:
        seen_indices: set[int] = set()
        for position, paragraph in enumerate(raw_paragraphs):
            invalid: list[str] = []
            if not isinstance(paragraph, dict):
                invalid.append("not_object")
            else:
                idx = paragraph.get("idx")
                if not isinstance(idx, int) or isinstance(idx, bool) or idx < 0:
                    invalid.append("invalid_idx")
                elif idx in seen_indices:
                    invalid.append("duplicate_idx")
                else:
                    seen_indices.add(idx)
                if (
                    not isinstance(paragraph.get("title"), str)
                    or not paragraph.get("title", "").strip()
                ):
                    invalid.append("invalid_title")
                if not isinstance(paragraph.get("paragraph_text"), str) or not paragraph.get(
                    "paragraph_text", ""
                ):
                    invalid.append("invalid_paragraph_text")
                if not isinstance(paragraph.get("is_supporting"), bool):
                    invalid.append("invalid_is_supporting")
                elif paragraph["is_supporting"]:
                    support_count += 1
            if invalid:
                errors.extend(f"invalid_paragraph:{position}:{code}" for code in invalid)
            else:
                paragraphs.append(paragraph)
    if row.get("answerable") is True and support_count == 0 and isinstance(raw_paragraphs, list):
        errors.append("missing_supporting_evidence")
    return example_id, errors, paragraphs, support_count, decomposition_steps


def inspect_dataset(
    input_path: Path,
    *,
    dataset_version: str = "unspecified",
    forbidden_ids_path: Path | None = None,
    assert_dev_split: bool = False,
) -> Inspection:
    if not input_path.is_file():
        raise FileNotFoundError(input_path)
    split_evidence = _source_split_check(input_path, assert_dev=assert_dev_split)
    source_bytes = input_path.read_bytes()
    source_hash = sha256_bytes(source_bytes)
    forbidden_ids, forbidden_hash = _read_forbidden_ids(forbidden_ids_path)
    rows: list[dict[str, Any]] = []
    errors_by_line: dict[int, list[str]] = {}
    missing_counts: Counter[str] = Counter()
    invalid_paragraph_count = 0
    support_counts: Counter[int] = Counter()
    unanswerable_count = 0
    decomposition_available = 0
    decomposition_missing = 0
    decomposition_steps = 0
    malformed_json_count = 0
    nonobject_count = 0
    duplicate_record_ids: set[str] = set()
    seen_ids: set[str] = set()
    valid_row_lines: dict[int, bool] = {}
    parsed_total = 0

    for line_number, raw_line in enumerate(source_bytes.decode("utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        parsed_total += 1
        try:
            row = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            malformed_json_count += 1
            errors_by_line[line_number] = [f"invalid_json:{exc.msg}"]
            continue
        if not isinstance(row, dict):
            nonobject_count += 1
            errors_by_line[line_number] = ["record_not_object"]
            continue
        example_id, errors, paragraphs, support_count, step_count = _validate_record(row)
        if example_id is not None:
            if example_id in seen_ids:
                duplicate_record_ids.add(example_id)
            seen_ids.add(example_id)
        missing_counts.update(
            error.removeprefix("missing:") for error in errors if error.startswith("missing:")
        )
        invalid_paragraph_count += sum(error.startswith("invalid_paragraph:") for error in errors)
        if row.get("answerable") is False:
            unanswerable_count += 1
        if "question_decomposition" not in row:
            decomposition_missing += 1
        elif isinstance(row.get("question_decomposition"), list):
            decomposition_available += 1
            decomposition_steps += step_count
        errors_by_line[line_number] = errors
        valid_row_lines[line_number] = not errors
        row["_inspection_line"] = line_number
        row["_inspection_id"] = example_id
        row["_inspection_paragraphs"] = paragraphs
        row["_inspection_support_count"] = support_count
        rows.append(row)

    duplicate_record_count = sum(1 for row in rows if row["_inspection_id"] in duplicate_record_ids)
    invalid_forbidden_ids = sorted(
        row["_inspection_id"]
        for row in rows
        if row["_inspection_id"] is not None and row["_inspection_id"] in forbidden_ids
    )
    eligible = tuple(
        row
        for row in rows
        if valid_row_lines.get(row["_inspection_line"], False)
        and row["_inspection_id"] not in duplicate_record_ids
        and row["_inspection_id"] not in forbidden_ids
        and row.get("answerable") is True
    )
    for row in eligible:
        support_counts[row["_inspection_support_count"]] += 1
    invalid_record_lines = sorted(line for line, errors in errors_by_line.items() if errors)
    report = {
        "schema_version": "musique-dataset-inspection-v1",
        "dataset": DATASET_NAME,
        "dataset_version": dataset_version,
        "split": SPLIT,
        "split_evidence": split_evidence,
        "source_path": str(input_path.resolve()),
        "source_sha256": source_hash,
        "total_nonblank_records": parsed_total,
        "parsed_object_records": len(rows),
        "unique_question_ids": len(seen_ids),
        "duplicate_question_ids": sorted(duplicate_record_ids),
        "duplicate_question_id_count": len(duplicate_record_ids),
        "records_with_duplicate_ids": duplicate_record_count,
        "malformed_json_lines": malformed_json_count,
        "non_object_records": nonobject_count,
        "invalid_record_count": len(invalid_record_lines),
        "invalid_record_lines": invalid_record_lines,
        "validation_errors_by_line": {
            str(line): errors for line, errors in errors_by_line.items() if errors
        },
        "missing_field_counts": dict(sorted(missing_counts.items())),
        "invalid_paragraph_record_count": invalid_paragraph_count,
        "unanswerable_records": unanswerable_count,
        "missing_supporting_evidence_records": sum(
            "missing_supporting_evidence" in errors for errors in errors_by_line.values()
        ),
        "eligible_answerable_unique_records": len(eligible),
        "eligible_supporting_paragraph_count_distribution": {
            str(count): number for count, number in sorted(support_counts.items())
        },
        "question_decomposition_available_records": decomposition_available,
        "question_decomposition_missing_records": decomposition_missing,
        "question_decomposition_steps_available": decomposition_steps,
        "forbidden_split_id_count": len(invalid_forbidden_ids),
        "forbidden_split_ids": invalid_forbidden_ids,
        "forbidden_ids_sha256": forbidden_hash,
    }
    # Keep source records unchanged in returned objects: all helper fields are held separately.
    clean_rows: list[dict[str, Any]] = []
    for row in rows:
        clean = {key: value for key, value in row.items() if not key.startswith("_inspection_")}
        clean_rows.append(clean)
    eligible_lines = {row["_inspection_line"] for row in eligible}
    eligible_clean = tuple(
        {key: value for key, value in row.items() if not key.startswith("_inspection_")}
        for row in rows
        if row["_inspection_line"] in eligible_lines
    )
    return Inspection(
        source_path=input_path.resolve(),
        source_sha256=source_hash,
        dataset_version=dataset_version,
        split=SPLIT,
        records=tuple(clean_rows),
        eligible=eligible_clean,
        paragraph_counts=dict(support_counts),
        report=report,
        forbidden_ids_sha256=forbidden_hash,
    )


def _selection_key(seed: int, example_id: str) -> str:
    return sha256_bytes(f"sha256-rank-v1\0{seed}\0{example_id}".encode())


def select_questions(
    eligible: tuple[dict[str, Any], ...], sample_size: int, seed: int
) -> list[dict[str, Any]]:
    if sample_size < 20:
        raise DatasetPreparationError("sample_size must be at least 20 to include dev_smoke_20")
    if len(eligible) < sample_size:
        raise DatasetPreparationError(
            f"Requested {sample_size} answerable development questions, but only "
            f"{len(eligible)} valid, unique, non-forbidden questions are available."
        )
    ranked = sorted(
        eligible,
        key=lambda row: (
            _selection_key(seed, str(row["id"])),
            str(row["id"]),
        ),
    )
    return ranked[:sample_size]


def _paragraph_identity(dataset_version: str, split: str, title: str, text_hash: str) -> str:
    identity = [DATASET_NAME, dataset_version, split, title, text_hash]
    return "musique-paragraph-v1:" + _canonical_digest(identity)


def build_paragraph_records(
    examples: list[dict[str, Any]],
    *,
    dataset_version: str,
    split: str,
    source_sha256: str,
) -> list[dict[str, Any]]:
    """Deduplicate identical titled text; retain every question/index/support occurrence."""
    by_id: dict[str, dict[str, Any]] = {}
    for example in examples:
        record_hash = _canonical_digest(example)
        for paragraph in example["paragraphs"]:
            text = paragraph["paragraph_text"]
            text_hash = sha256_bytes(text.encode("utf-8"))
            paragraph_id = _paragraph_identity(
                dataset_version, split, paragraph["title"], text_hash
            )
            item = by_id.setdefault(
                paragraph_id,
                {
                    "source_paragraph_id": paragraph_id,
                    "dataset": DATASET_NAME,
                    "dataset_version": dataset_version,
                    "split": split,
                    "title": paragraph["title"],
                    "original_text": text,
                    "content_sha256": text_hash,
                    "source_dataset_sha256": source_sha256,
                    "start_offset": 0,
                    "end_offset": len(text),
                    "offset_unit": "Python Unicode code points in exact unmodified paragraph_text",
                    "occurrences": [],
                },
            )
            if item["original_text"] != text:
                raise DatasetPreparationError("Paragraph identity collision with different text")
            item["occurrences"].append(
                {
                    "question_id": example["id"],
                    "source_record_sha256": record_hash,
                    "original_paragraph_index": paragraph["idx"],
                    "is_supporting": paragraph["is_supporting"],
                }
            )
    result = list(by_id.values())
    for item in result:
        item["occurrences"].sort(
            key=lambda occurrence: (
                str(occurrence["question_id"]),
                occurrence["original_paragraph_index"],
            )
        )
    return sorted(result, key=lambda item: item["source_paragraph_id"])


def build_import_records(paragraph_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build DB-free import records; service-allocated identifiers remain null/unassigned."""
    return [
        {
            "schema_version": "neurograph-paragraph-import-v1",
            "source_paragraph_id": item["source_paragraph_id"],
            "document_title": item["title"],
            "exact_original_text": item["original_text"],
            "dataset_provenance": {
                "dataset": item["dataset"],
                "dataset_version": item["dataset_version"],
                "split": item["split"],
                "source_dataset_sha256": item["source_dataset_sha256"],
            },
            "question_references": [
                {
                    "question_id": occurrence["question_id"],
                    "original_paragraph_index": occurrence["original_paragraph_index"],
                }
                for occurrence in item["occurrences"]
            ],
            "supporting_question_references": [
                {
                    "question_id": occurrence["question_id"],
                    "original_paragraph_index": occurrence["original_paragraph_index"],
                }
                for occurrence in item["occurrences"]
                if occurrence["is_supporting"]
            ],
            "non_supporting_question_references": [
                {
                    "question_id": occurrence["question_id"],
                    "original_paragraph_index": occurrence["original_paragraph_index"],
                }
                for occurrence in item["occurrences"]
                if not occurrence["is_supporting"]
            ],
            "source_record_sha256s": sorted(
                {occurrence["source_record_sha256"] for occurrence in item["occurrences"]}
            ),
            "content_sha256": item["content_sha256"],
            "original_offsets": {
                "start": 0,
                "end": len(item["original_text"]),
                "unit": "Python Unicode code points",
            },
            "neurograph_ids": {
                "document_id": None,
                "snapshot_revision": None,
                "chunk_ids": [],
                "canonical_source_span_ids": [],
                "allocation": "allocated by the future document ingestion service",
            },
        }
        for item in paragraph_records
    ]


def build_annotation_readiness(
    examples: list[dict[str, Any]], paragraph_records: list[dict[str, Any]]
) -> dict[str, Any]:
    question_rows = []
    multi_support = []
    for example in examples:
        support = [p for p in example["paragraphs"] if p["is_supporting"]]
        if len(support) > 1:
            multi_support.append(str(example["id"]))
        decomposition = example.get("question_decomposition")
        steps = decomposition if isinstance(decomposition, list) else []
        valid_para_refs = [
            step.get("paragraph_support_idx")
            for step in steps
            if isinstance(step, dict)
            and isinstance(step.get("paragraph_support_idx"), int)
            and not isinstance(step.get("paragraph_support_idx"), bool)
        ]
        question_rows.append(
            {
                "question_id": example["id"],
                "supporting_paragraph_count": len(support),
                "supporting_paragraph_indices": [p["idx"] for p in support],
                "question_decomposition_available": isinstance(decomposition, list),
                "question_decomposition_step_count": len(steps),
                "decomposition_paragraph_support_indices": valid_para_refs,
                "relation_annotations_available": False,
                "entity_annotations_available": False,
                "exact_sentence_span_annotations_available": False,
                "review_status": "not_annotated",
            }
        )
    supporting_occurrences = sum(
        occurrence["is_supporting"]
        for paragraph in paragraph_records
        for occurrence in paragraph["occurrences"]
    )
    return {
        "schema_version": "musique-annotation-readiness-v1",
        "dataset": DATASET_NAME,
        "question_count": len(examples),
        "deduplicated_paragraph_count": len(paragraph_records),
        "questions_with_multiple_supporting_paragraphs": multi_support,
        "questions_with_multiple_supporting_paragraph_count": len(multi_support),
        "question_decomposition_available_count": sum(
            row["question_decomposition_available"] for row in question_rows
        ),
        "supporting_paragraph_reference_occurrences": supporting_occurrences,
        "questions_missing_relation_annotations": len(examples),
        "questions_missing_entity_annotations": len(examples),
        "supporting_paragraphs_missing_exact_sentence_spans": supporting_occurrences,
        "annotation_note": (
            "MuSiQue support labels identify paragraphs, not gold graph relations or verified "
            "sentence spans. Whole-paragraph offsets in the import manifest are not sentence-level "
            "verification. Question decompositions are evaluation metadata and are not runtime "
            "plans."
        ),
        "questions": question_rows,
    }


def _manifest_row(
    example: dict[str, Any], *, position: int, source_sha256: str, seed: int, version: str
) -> dict[str, Any]:
    return {
        "manifest_schema_version": "musique-question-sample-v1",
        "dataset": DATASET_NAME,
        "dataset_version": version,
        "split": SPLIT,
        "source_dataset_sha256": source_sha256,
        "seed": seed,
        "selection_policy": (
            "sha256-rank-v1; rank sha256(policy NUL seed NUL original id), tie-break by id"
        ),
        "selection_rank": position,
        "example": example,
    }


def _metadata(
    *,
    inspection: Inspection,
    sample_size: int,
    seed: int,
    selected: list[dict[str, Any]],
    manifest_path: Path,
) -> dict[str, Any]:
    return {
        "schema_version": "musique-sample-metadata-v1",
        "dataset": DATASET_NAME,
        "dataset_version": inspection.dataset_version,
        "split": SPLIT,
        "source_path": str(inspection.source_path),
        "source_sha256": inspection.source_sha256,
        "sample_size": sample_size,
        "seed": seed,
        "selection_policy": "sha256-rank-v1",
        "sample_manifest": str(manifest_path),
        "selected_question_ids": [row["id"] for row in selected],
        "created_at_utc": datetime.now(UTC).isoformat(),
        "preparation_software_version": PREPARATION_VERSION,
        "python_version": sys.version.split()[0],
        "split_validation": inspection.report["split_evidence"],
        "forbidden_ids_sha256": inspection.forbidden_ids_sha256,
    }


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            stream.write("\n")


def prepare_dataset(
    input_path: Path,
    output_dir: Path,
    *,
    sample_size: int = 500,
    seed: int = 42,
    dataset_version: str = "unspecified",
    forbidden_ids_path: Path | None = None,
    assert_dev_split: bool = False,
    smoke_size: int = 20,
) -> dict[str, Path]:
    if sample_size < smoke_size or smoke_size != 20:
        raise DatasetPreparationError(
            "sample_size must be >=20; this protocol fixes smoke_size at 20"
        )
    manifests_dir = output_dir / "manifests"
    full_manifest = manifests_dir / f"dev_{sample_size}.jsonl"
    smoke_manifest = manifests_dir / "dev_smoke_20.jsonl"
    output_paths = [
        full_manifest,
        manifests_dir / f"dev_{sample_size}.metadata.json",
        smoke_manifest,
        manifests_dir / "dev_smoke_20.metadata.json",
        output_dir / "paragraphs" / "paragraphs.jsonl",
        output_dir / "import_manifest.jsonl",
        output_dir / "reports" / "annotation_readiness.json",
    ]
    existing = [str(path) for path in output_paths if path.exists()]
    if existing:
        raise DatasetPreparationError(
            "Refusing to overwrite existing preparation output: " + ", ".join(existing)
        )
    inspection = inspect_dataset(
        input_path,
        dataset_version=dataset_version,
        forbidden_ids_path=forbidden_ids_path,
        assert_dev_split=assert_dev_split,
    )
    report_path = output_dir / "reports" / "validation_report.json"
    # Write validation findings even when the sample cannot be created.
    _write_json(report_path, inspection.report)
    selected = select_questions(inspection.eligible, sample_size, seed)
    smoke = selected[:smoke_size]
    paragraph_records = build_paragraph_records(
        selected,
        dataset_version=dataset_version,
        split=SPLIT,
        source_sha256=inspection.source_sha256,
    )
    import_records = build_import_records(paragraph_records)
    annotation_report = build_annotation_readiness(selected, paragraph_records)
    full_rows = [
        _manifest_row(
            example,
            position=index,
            source_sha256=inspection.source_sha256,
            seed=seed,
            version=dataset_version,
        )
        for index, example in enumerate(selected, start=1)
    ]
    smoke_rows = [
        _manifest_row(
            example,
            position=index,
            source_sha256=inspection.source_sha256,
            seed=seed,
            version=dataset_version,
        )
        for index, example in enumerate(smoke, start=1)
    ]
    _write_jsonl(full_manifest, full_rows)
    full_meta = output_paths[1]
    _write_json(
        full_meta,
        _metadata(
            inspection=inspection,
            sample_size=sample_size,
            seed=seed,
            selected=selected,
            manifest_path=full_manifest,
        ),
    )
    _write_jsonl(smoke_manifest, smoke_rows)
    _write_json(
        output_paths[3],
        _metadata(
            inspection=inspection,
            sample_size=smoke_size,
            seed=seed,
            selected=smoke,
            manifest_path=smoke_manifest,
        ),
    )
    _write_jsonl(output_dir / "paragraphs" / "paragraphs.jsonl", paragraph_records)
    _write_jsonl(output_dir / "import_manifest.jsonl", import_records)
    _write_json(output_dir / "reports" / "annotation_readiness.json", annotation_report)
    return {
        "validation_report": report_path,
        "full_manifest": full_manifest,
        "smoke_manifest": smoke_manifest,
        "paragraph_manifest": output_dir / "paragraphs" / "paragraphs.jsonl",
        "import_manifest": output_dir / "import_manifest.jsonl",
        "annotation_readiness": output_dir / "reports" / "annotation_readiness.json",
    }


def export_import_manifest(paragraph_manifest: Path, output_path: Path) -> int:
    paragraph_rows = _read_jsonl(paragraph_manifest)
    imports = build_import_records(paragraph_rows)
    _write_jsonl(output_path, imports)
    return len(imports)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DatasetPreparationError(f"Invalid JSONL at {path}:{line_number}") from exc
            if not isinstance(row, dict):
                raise DatasetPreparationError(f"Expected JSON object at {path}:{line_number}")
            rows.append(row)
    return rows


def verify_prepared_output(
    input_path: Path,
    output_dir: Path,
    *,
    forbidden_ids_path: Path | None = None,
) -> dict[str, Any]:
    source_sha = sha256_bytes(input_path.read_bytes())
    manifests_dir = output_dir / "manifests"
    full_meta_paths = sorted(
        path
        for path in manifests_dir.glob("dev_*.metadata.json")
        if re.fullmatch(r"dev_\d+\.metadata\.json", path.name)
    )
    if len(full_meta_paths) != 1:
        raise DatasetPreparationError(
            f"Expected exactly one dev_N metadata file; found {len(full_meta_paths)}"
        )
    full_meta = json.loads(full_meta_paths[0].read_text(encoding="utf-8"))
    smoke_meta_path = manifests_dir / "dev_smoke_20.metadata.json"
    smoke_meta = json.loads(smoke_meta_path.read_text(encoding="utf-8"))
    if source_sha != full_meta.get("source_sha256") or source_sha != smoke_meta.get(
        "source_sha256"
    ):
        raise DatasetPreparationError("Source dataset checksum does not match saved manifests")
    expected_forbidden_hash = full_meta.get("forbidden_ids_sha256")
    if expected_forbidden_hash and forbidden_ids_path is None:
        raise DatasetPreparationError(
            "Preparation used --forbidden-ids; provide that file again to verify selection"
        )
    inspection = inspect_dataset(
        input_path,
        dataset_version=full_meta["dataset_version"],
        forbidden_ids_path=forbidden_ids_path,
        assert_dev_split=full_meta.get("split_validation") == "caller_asserted_dev_split",
    )
    if inspection.forbidden_ids_sha256 != expected_forbidden_hash:
        raise DatasetPreparationError("Forbidden-split ID file checksum does not match metadata")
    full_manifest = _read_jsonl(manifests_dir / f"dev_{full_meta['sample_size']}.jsonl")
    smoke_manifest = _read_jsonl(manifests_dir / "dev_smoke_20.jsonl")
    full_ids = [str(row["example"]["id"]) for row in full_manifest]
    smoke_ids = [str(row["example"]["id"]) for row in smoke_manifest]
    if (
        len(full_ids) != int(full_meta["sample_size"])
        or len(full_ids) != len(set(full_ids))
        or len(smoke_ids) != 20
    ):
        raise DatasetPreparationError("Sample manifests contain duplicate IDs or wrong smoke size")
    if smoke_ids != full_ids[:20]:
        raise DatasetPreparationError("Smoke manifest is not the first 20 full-sample questions")
    expected_examples = select_questions(
        inspection.eligible, int(full_meta["sample_size"]), int(full_meta["seed"])
    )
    expected_ids = [str(row["id"]) for row in expected_examples]
    if full_ids != expected_ids:
        raise DatasetPreparationError("Full sample does not match deterministic selection policy")
    source_by_id = {str(row["id"]): row for row in inspection.eligible}
    if any(row["example"] != source_by_id[str(row["example"]["id"])] for row in full_manifest):
        raise DatasetPreparationError("Sample manifest example content differs from source JSONL")
    if any(row.get("split") != SPLIT for row in [*full_manifest, *smoke_manifest]):
        raise DatasetPreparationError("Manifest contains a non-development split")
    paragraphs = _read_jsonl(output_dir / "paragraphs" / "paragraphs.jsonl")
    paragraph_ids: set[str] = set()
    for paragraph in paragraphs:
        text = paragraph.get("original_text")
        if not isinstance(text, str):
            raise DatasetPreparationError("Paragraph manifest is missing original text")
        content_hash = sha256_bytes(text.encode("utf-8"))
        if content_hash != paragraph.get("content_sha256"):
            raise DatasetPreparationError("Paragraph content checksum mismatch")
        expected_id = _paragraph_identity(
            paragraph["dataset_version"], paragraph["split"], paragraph["title"], content_hash
        )
        if expected_id != paragraph.get("source_paragraph_id"):
            raise DatasetPreparationError("Stable paragraph ID mismatch")
        if paragraph.get("start_offset") != 0 or paragraph.get("end_offset") != len(text):
            raise DatasetPreparationError("Paragraph original offsets are incorrect")
        if paragraph["source_paragraph_id"] in paragraph_ids:
            raise DatasetPreparationError("Paragraph manifest contains duplicate stable IDs")
        paragraph_ids.add(paragraph["source_paragraph_id"])
        if not paragraph.get("occurrences"):
            raise DatasetPreparationError("Paragraph has no question-to-paragraph references")
        if any(str(ref["question_id"]) not in full_ids for ref in paragraph["occurrences"]):
            raise DatasetPreparationError(
                "Paragraph occurrence references an out-of-sample question"
            )
    imports = _read_jsonl(output_dir / "import_manifest.jsonl")
    if {item["source_paragraph_id"] for item in imports} != paragraph_ids:
        raise DatasetPreparationError(
            "Import manifest paragraph IDs do not match paragraph manifest"
        )
    return {
        "status": "verified",
        "source_sha256": source_sha,
        "sample_size": len(full_ids),
        "smoke_size": len(smoke_ids),
        "smoke_is_subset": True,
        "paragraph_count": len(paragraph_ids),
        "import_record_count": len(imports),
    }
