"""Deterministic offline planning and resumable PostgreSQL/Qdrant staging for MuSiQue."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import Engine, func, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.retrieval_config import RetrievalSettings
from app.models.dataset_imports import dataset_import_jobs, dataset_paragraph_map
from app.models.documents import chunks, documents, revisions, snapshots
from app.schemas.retrieval import IndexedChunk
from app.services.chunking import chunk_document
from app.services.documents import (
    NORMALIZATION_VERSION,
    ExtractedDocument,
    Section,
    digest,
    normalize,
    stable_id,
)
from app.services.musique_preparation import _paragraph_identity

CONTRACT_VERSION = "musique-staging-import-v1"
SOURCE_GROUP_POLICY = "musique-unknown-origin-v1"
DATASET_NAME = "musique-ans"
EXPECTED_SOURCE_SHA256 = "15fa63794d18a94ce12411aca6e2327e65b6e83b0b1490efab3f1962e48abf3b"
DEFAULT_BATCH_SIZE = 128
EXPECTED_PARAGRAPH_COUNT = 6858
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class DatasetImportError(ValueError):
    """An input, identity, or state conflict that must not be repaired implicitly."""


@dataclass(frozen=True)
class Occurrence:
    occurrence_id: str
    question_id: str
    original_paragraph_index: int


@dataclass(frozen=True)
class Paragraph:
    source_paragraph_id: str
    title: str
    text: str
    content_sha256: str
    occurrences: tuple[Occurrence, ...]
    title_sha256: str
    title_group_key: str
    source_key: str
    document_id: UUID


@dataclass(frozen=True)
class PlannedParagraph:
    paragraph: Paragraph
    chunks: tuple[IndexedChunk, ...]


@dataclass(frozen=True)
class ImportPlan:
    input_dir: Path
    cohort: str
    corpus_id: str
    source_sha256: str
    prepared_manifest_sha256: str
    paragraph_manifest_sha256: str
    manifest_sha256: str
    canonical_map_sha256: str
    confirmation_digest: str
    snapshot_revision: UUID
    source_group: UUID
    chunk_profile: dict[str, Any]
    embedding_identity: dict[str, Any]
    paragraphs: tuple[PlannedParagraph, ...]
    occurrence_count: int
    duplicate_count: int
    possible_duplicate_pairs: tuple[tuple[str, str], ...]

    @property
    def chunk_count(self) -> int:
        return sum(len(item.chunks) for item in self.paragraphs)


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise DatasetImportError(f"Duplicate JSON key: {key}")
        value[key] = item
    return value


def _jsonl(
    path: Path, *, discard_fields: frozenset[str] = frozenset()
) -> tuple[bytes, list[dict[str, Any]]]:
    raw = path.read_bytes()
    try:
        decoded = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise DatasetImportError(f"Input is not valid UTF-8: {path.name}") from exc
    if decoded.startswith("\ufeff"):
        raise DatasetImportError(f"UTF-8 BOM is not allowed: {path.name}")
    rows: list[dict[str, Any]] = []
    # JSONL records are delimited only by LF. str.splitlines() also treats Unicode separators
    # inside exact source text as record boundaries and would corrupt otherwise valid content.
    for number, line in enumerate(decoded.split("\n"), start=1):
        if line.endswith("\r"):
            line = line[:-1]
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=_unique_object)
        except (json.JSONDecodeError, DatasetImportError) as exc:
            raise DatasetImportError(f"Invalid JSON at {path.name}:{number}") from exc
        if not isinstance(row, dict):
            raise DatasetImportError(f"Expected JSON object at {path.name}:{number}")
        rows.append({key: value for key, value in row.items() if key not in discard_fields})
    return raw, rows


def _sample_question_ids(path: Path, expected_source_sha256: str) -> tuple[bytes, list[str]]:
    """Read only IDs from the sample envelope; answers and labels are not retained."""
    raw = path.read_bytes()
    try:
        decoded = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise DatasetImportError("Sample manifest is not valid UTF-8") from exc
    if decoded.startswith("\ufeff"):
        raise DatasetImportError("UTF-8 BOM is not allowed in the sample manifest")
    ids: list[str] = []
    for rank, line in enumerate(decoded.split("\n"), start=1):
        if line.endswith("\r"):
            line = line[:-1]
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=_unique_object)
        except (json.JSONDecodeError, DatasetImportError) as exc:
            raise DatasetImportError(f"Sample manifest JSON is invalid at line {rank}") from exc
        example = row.get("example") if isinstance(row, dict) else None
        question_id = example.get("id") if isinstance(example, dict) else None
        if (
            not isinstance(row, dict)
            or row.get("manifest_schema_version") != "musique-question-sample-v1"
            or row.get("dataset") != DATASET_NAME
            or row.get("dataset_version") != "v1.0"
            or row.get("split") != "dev"
            or row.get("source_dataset_sha256") != expected_source_sha256
            or row.get("selection_rank") != rank
            or not isinstance(question_id, str)
            or not question_id
        ):
            raise DatasetImportError(f"Sample manifest identity is invalid at line {rank}")
        ids.append(question_id)
        del row
    return raw, ids


def _title_group_key(title: str) -> str:
    # Audit-only normalization. It never assigns the source_group.
    normalized = unicodedata.normalize("NFKC", title)
    normalized = " ".join(normalized.split()).casefold()
    return sha256_bytes(normalized.encode("utf-8"))


def _cohort_metadata_path(input_dir: Path, cohort: str) -> Path:
    if cohort == "musique-ans-v1-0-dev-smoke20":
        stem = "dev_smoke_20"
    elif cohort == "musique-ans-v1-0-dev500":
        stem = "dev_500"
    else:
        raise DatasetImportError("Cohort must be the frozen smoke20 or dev500 cohort slug")
    return input_dir / "manifests" / f"{stem}.metadata.json"


def _cohort_sample_path(input_dir: Path, cohort: str) -> Path:
    if cohort == "musique-ans-v1-0-dev-smoke20":
        stem = "dev_smoke_20"
    elif cohort == "musique-ans-v1-0-dev500":
        stem = "dev_500"
    else:
        raise DatasetImportError("Cohort must be the frozen smoke20 or dev500 cohort slug")
    return input_dir / "manifests" / f"{stem}.jsonl"


def _source_paragraphs(source_bytes: bytes, selected_ids: set[str]) -> dict[str, dict[str, Any]]:
    """Extract only selected paragraph provenance fields from raw JSONL; discard labels."""
    expected: dict[str, dict[str, Any]] = {}
    seen_questions: set[str] = set()
    try:
        lines = source_bytes.decode("utf-8", errors="strict").split("\n")
    except UnicodeDecodeError as exc:
        raise DatasetImportError("Raw source dataset is not valid UTF-8") from exc
    for number, line in enumerate(lines, start=1):
        if line.endswith("\r"):
            line = line[:-1]
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=_unique_object)
        except (json.JSONDecodeError, DatasetImportError) as exc:
            raise DatasetImportError(f"Raw source JSON is invalid at line {number}") from exc
        if not isinstance(row, dict):
            raise DatasetImportError(f"Raw source row is not an object at line {number}")
        question_id = row.get("id")
        if not isinstance(question_id, str) or question_id not in selected_ids:
            continue
        if question_id in seen_questions:
            raise DatasetImportError("Selected question ID is duplicated in raw source")
        seen_questions.add(question_id)
        if row.get("answerable") is not True:
            raise DatasetImportError("Selected cohort contains a non-answerable question")
        candidate_paragraphs = row.get("paragraphs")
        if not isinstance(candidate_paragraphs, list):
            raise DatasetImportError("Selected raw source row has no paragraph list")
        for paragraph in candidate_paragraphs:
            if not isinstance(paragraph, dict):
                raise DatasetImportError("Selected raw source paragraph is not an object")
            title = paragraph.get("title")
            text_value = paragraph.get("paragraph_text")
            index = paragraph.get("idx")
            if (
                not isinstance(title, str)
                or not title
                or not isinstance(text_value, str)
                or not text_value
                or not isinstance(index, int)
                or isinstance(index, bool)
                or index < 0
            ):
                raise DatasetImportError("Selected raw source paragraph fields are invalid")
            text_hash = sha256_bytes(text_value.encode("utf-8", errors="strict"))
            paragraph_id = _paragraph_identity("v1.0", "dev", title, text_hash)
            record = expected.setdefault(
                paragraph_id,
                {
                    "title": title,
                    "text": text_value,
                    "content_sha256": text_hash,
                    "occurrences": set(),
                },
            )
            if (record["title"], record["text"], record["content_sha256"]) != (
                title,
                text_value,
                text_hash,
            ):
                raise DatasetImportError("Raw paragraph identity collision")
            record["occurrences"].add((question_id, index))
    if seen_questions != selected_ids:
        raise DatasetImportError("Sample manifest question IDs do not match the raw dataset")
    return expected


def build_import_plan(
    input_dir: Path,
    *,
    cohort: str,
    source_path: Path,
) -> ImportPlan:
    """Validate prepared files and create canonical identities without side effects."""
    input_dir = input_dir.resolve()
    source_path = source_path.resolve()
    import_path = input_dir / "import_manifest.jsonl"
    paragraph_path = input_dir / "paragraphs" / "paragraphs.jsonl"
    metadata_path = _cohort_metadata_path(input_dir, cohort)
    sample_path = _cohort_sample_path(input_dir, cohort)
    for path in (import_path, paragraph_path, metadata_path, sample_path, source_path):
        if not path.is_file():
            raise DatasetImportError(f"Required input is missing: {path}")

    source_bytes = source_path.read_bytes()
    source_sha = sha256_bytes(source_bytes)
    if source_sha != EXPECTED_SOURCE_SHA256:
        raise DatasetImportError("Raw MuSiQue source checksum does not match the audited release")

    try:
        metadata_raw = metadata_path.read_bytes()
        sample_metadata = json.loads(metadata_raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError, DatasetImportError) as exc:
        raise DatasetImportError("Sample metadata is invalid") from exc
    selected = sample_metadata.get("selected_question_ids")
    if (
        sample_metadata.get("schema_version") != "musique-sample-metadata-v1"
        or sample_metadata.get("dataset") != DATASET_NAME
        or sample_metadata.get("dataset_version") != "v1.0"
        or sample_metadata.get("split") != "dev"
        or sample_metadata.get("source_sha256") != source_sha
        or sample_metadata.get("selection_policy") != "sha256-rank-v1"
        or not isinstance(selected, list)
        or not selected
        or any(not isinstance(item, str) or not item for item in selected)
        or len(set(selected)) != len(selected)
    ):
        raise DatasetImportError("Sample metadata does not match the verified dataset identity")
    if cohort.endswith("smoke20") and len(selected) != 20:
        raise DatasetImportError("Smoke cohort must name exactly 20 questions")
    if cohort.endswith("dev500") and len(selected) != 500:
        raise DatasetImportError("Validation cohort must name exactly 500 questions")
    if sample_metadata.get("sample_size") != len(selected):
        raise DatasetImportError("Sample metadata size does not match selected question IDs")
    selected_ids = set(selected)
    sample_raw, sample_ids = _sample_question_ids(sample_path, source_sha)
    if sample_ids != selected:
        raise DatasetImportError("Sample manifest order/IDs do not match sample metadata")
    if Path(str(sample_metadata.get("sample_manifest", ""))).name != sample_path.name:
        raise DatasetImportError("Sample metadata points to a different sample manifest")
    raw_paragraphs = _source_paragraphs(source_bytes, selected_ids)

    import_raw, raw_rows = _jsonl(
        import_path,
        discard_fields=frozenset(
            {"supporting_question_references", "non_supporting_question_references"}
        ),
    )
    paragraph_raw, paragraph_rows = _jsonl(
        paragraph_path, discard_fields=frozenset({"occurrences"})
    )
    if len(raw_rows) != EXPECTED_PARAGRAPH_COUNT or len(paragraph_rows) != EXPECTED_PARAGRAPH_COUNT:
        raise DatasetImportError("Prepared paragraph manifests do not match audited 6,858 count")

    paragraph_aux: dict[str, dict[str, Any]] = {}
    for row in paragraph_rows:
        required = {
            "source_paragraph_id",
            "dataset",
            "dataset_version",
            "split",
            "title",
            "original_text",
            "content_sha256",
            "source_dataset_sha256",
            "start_offset",
            "end_offset",
            "offset_unit",
        }
        if not required.issubset(row):
            raise DatasetImportError("Paragraph manifest row is missing required provenance fields")
        text_value = row["original_text"]
        if not isinstance(text_value, str) or not text_value or "\0" in text_value:
            raise DatasetImportError("Paragraph text is empty or contains NUL")
        try:
            text_bytes = text_value.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise DatasetImportError("Paragraph text contains invalid Unicode") from exc
        if text_value.startswith("\ufeff"):
            raise DatasetImportError("Paragraph text starts with a BOM")
        actual_hash = sha256_bytes(text_bytes)
        if actual_hash != row["content_sha256"]:
            raise DatasetImportError("Paragraph content hash mismatch")
        if row["source_dataset_sha256"] != source_sha:
            raise DatasetImportError("Paragraph row references a different source dataset")
        expected_id = _paragraph_identity("v1.0", "dev", row["title"], actual_hash)
        if row["source_paragraph_id"] != expected_id:
            raise DatasetImportError("Stable paragraph identity mismatch")
        if row["start_offset"] != 0 or row["end_offset"] != len(text_value):
            raise DatasetImportError("Original paragraph offsets do not match exact text")
        if (
            row["dataset"] != DATASET_NAME
            or row["dataset_version"] != "v1.0"
            or row["split"] != "dev"
        ):
            raise DatasetImportError("Paragraph row dataset identity mismatch")
        old_aux = paragraph_aux.get(row["source_paragraph_id"])
        if old_aux is not None:
            if old_aux != row:
                raise DatasetImportError(
                    "Duplicate paragraph identity has conflicting manifest data"
                )
            raise DatasetImportError("Paragraph manifest contains a duplicate identity")
        paragraph_aux[row["source_paragraph_id"]] = row

    # Current Phase 9.1 export includes support-reference fields for evaluator tooling. The
    # importer intentionally reads only the allowlisted non-label fields below and never places
    # the discarded keys in a persistence object, vector payload, graph event, or output map.
    allowed_core = {
        "schema_version",
        "source_paragraph_id",
        "document_title",
        "exact_original_text",
        "dataset_provenance",
        "question_references",
        "source_record_sha256s",
        "content_sha256",
        "original_offsets",
        "neurograph_ids",
        "supporting_question_references",
        "non_supporting_question_references",
    }
    by_id: dict[str, dict[str, Any]] = {}
    possible_duplicates: dict[str, str] = {}
    duplicates = 0
    for row in raw_rows:
        if set(row) - allowed_core:
            raise DatasetImportError("Import row has unexpected fields")
        if row.get("schema_version") != "neurograph-paragraph-import-v1":
            raise DatasetImportError("Unsupported paragraph import schema")
        paragraph_id = row.get("source_paragraph_id")
        if not isinstance(paragraph_id, str) or not paragraph_id:
            raise DatasetImportError("Paragraph identity is invalid")
        source = paragraph_aux.get(paragraph_id)
        if source is None:
            raise DatasetImportError("Import row has no matching paragraph manifest record")
        provenance = row.get("dataset_provenance")
        if not isinstance(provenance, dict) or provenance != {
            "dataset": DATASET_NAME,
            "dataset_version": "v1.0",
            "split": "dev",
            "source_dataset_sha256": source_sha,
        }:
            raise DatasetImportError("Import row dataset provenance mismatch")
        title = row.get("document_title")
        paragraph_text = row.get("exact_original_text")
        if title != source["title"] or paragraph_text != source["original_text"]:
            raise DatasetImportError("Import row text/title differs from paragraph manifest")
        if not isinstance(title, str) or not title or len(title) > 255:
            raise DatasetImportError("Paragraph title is invalid for canonical document storage")
        if row.get("content_sha256") != source["content_sha256"]:
            raise DatasetImportError("Import row content hash conflicts with paragraph manifest")
        offsets = row.get("original_offsets")
        if (
            not isinstance(offsets, dict)
            or offsets.get("start") != 0
            or offsets.get("end") != len(paragraph_text)
        ):
            raise DatasetImportError("Import row original offsets mismatch")
        if offsets.get("unit") != "Python Unicode code points":
            raise DatasetImportError("Unsupported original offset unit")
        occurrences = row.get("question_references")
        if not isinstance(occurrences, list):
            raise DatasetImportError("Import row question references must be a list")
        filtered: list[dict[str, Any]] = []
        for occurrence in occurrences:
            if not isinstance(occurrence, dict) or set(occurrence) != {
                "question_id",
                "original_paragraph_index",
            }:
                raise DatasetImportError("Occurrence reference contains unexpected metadata")
            question_id = occurrence["question_id"]
            index = occurrence["original_paragraph_index"]
            if (
                not isinstance(question_id, str)
                or not isinstance(index, int)
                or isinstance(index, bool)
                or index < 0
            ):
                raise DatasetImportError("Invalid paragraph occurrence reference")
            if question_id in selected_ids:
                occurrence_key = sha256_bytes(
                    _canonical_json([cohort, question_id, paragraph_id, index])
                )
                filtered.append(
                    {
                        "occurrence_id": f"musique-occurrence-v1:{occurrence_key}",
                        "question_id": question_id,
                        "original_paragraph_index": index,
                    }
                )
        if not filtered:
            continue
        core = {
            "source_paragraph_id": paragraph_id,
            "title": title,
            "text": paragraph_text,
            "content_sha256": source["content_sha256"],
            "occurrences": sorted(
                {item["occurrence_id"]: item for item in filtered}.values(),
                key=lambda item: item["occurrence_id"],
            ),
        }
        old = by_id.get(paragraph_id)
        if old is not None:
            if (old["content_sha256"], old["title"]) != (core["content_sha256"], core["title"]):
                raise DatasetImportError("Duplicate paragraph ID has conflicting content")
            duplicates += 1
            core["occurrences"] = sorted(
                {
                    item["occurrence_id"]: item for item in old["occurrences"] + core["occurrences"]
                }.values(),
                key=lambda item: item["occurrence_id"],
            )
        by_id[paragraph_id] = core
        same_text = possible_duplicates.get(core["content_sha256"])
        if same_text is not None and same_text != paragraph_id:
            possible_duplicates[core["content_sha256"]] = min(same_text, paragraph_id)
        else:
            possible_duplicates[core["content_sha256"]] = paragraph_id

    if not by_id:
        raise DatasetImportError("The selected cohort has no paragraph occurrences")
    if set(by_id) != set(raw_paragraphs):
        raise DatasetImportError(
            "Prepared paragraphs do not exactly cover selected raw occurrences"
        )
    for paragraph_id, expected in raw_paragraphs.items():
        imported = by_id[paragraph_id]
        imported_occurrences = {
            (item["question_id"], item["original_paragraph_index"])
            for item in imported["occurrences"]
        }
        if (
            imported["title"] != expected["title"]
            or imported["text"] != expected["text"]
            or imported["content_sha256"] != expected["content_sha256"]
            or imported_occurrences != expected["occurrences"]
        ):
            raise DatasetImportError("Prepared paragraph or occurrence differs from raw source")
    corpus_id = cohort
    source_group = stable_id("origin", corpus_id, SOURCE_GROUP_POLICY)
    retrieval = RetrievalSettings()
    profile = retrieval.chunking
    embedding_identity = retrieval.embedding.identity()
    paragraph_items: list[PlannedParagraph] = []
    paragraph_manifest: list[dict[str, Any]] = []
    duplicate_text_ids: dict[str, list[str]] = {}
    seen_selected_questions: set[str] = set()
    for paragraph_id in sorted(by_id):
        item = by_id[paragraph_id]
        source_key = f"dataset:musique-ans:v1.0:dev:{paragraph_id}"
        if len(source_key) > 255:
            raise DatasetImportError("Canonical source key exceeds the database limit")
        document_id = stable_id("document", corpus_id, source_key)
        paragraph = Paragraph(
            source_paragraph_id=paragraph_id,
            title=item["title"],
            text=item["text"],
            content_sha256=item["content_sha256"],
            occurrences=tuple(Occurrence(**occurrence) for occurrence in item["occurrences"]),
            title_sha256=sha256_bytes(item["title"].encode("utf-8")),
            title_group_key=_title_group_key(item["title"]),
            source_key=source_key,
            document_id=document_id,
        )
        seen_selected_questions.update(item.question_id for item in paragraph.occurrences)
        original_bytes = paragraph.text.encode("utf-8")
        document = ExtractedDocument(
            filename=source_key,
            media_type="text/plain",
            file_digest=sha256_bytes(original_bytes),
            sections=(Section(paragraph.text),),
        )
        generated = chunk_document(
            document, UUID(int=0), document_id, profile, retrieval.max_snapshot_chunks
        )
        # Rebuild with the final snapshot after it is determined below. Chunk offsets and IDs are
        # snapshot-dependent, so this provisional pass is used only to calculate the expected count.
        paragraph_manifest.append(
            {
                "source_paragraph_id": paragraph_id,
                "title_sha256": paragraph.title_sha256,
                "content_sha256": paragraph.content_sha256,
                "document_id": str(document_id),
                "source_key": source_key,
                "original_char_length": len(paragraph.text),
                "chunk_count": len(generated),
            }
        )
        duplicate_text_ids.setdefault(paragraph.content_sha256, []).append(paragraph_id)
        paragraph_items.append(PlannedParagraph(paragraph, ()))

    if seen_selected_questions != selected_ids:
        missing = sorted(selected_ids - seen_selected_questions)
        raise DatasetImportError(
            f"Selected questions are missing paragraph occurrences ({len(missing)} missing)"
        )

    paragraph_manifest_sha = sha256_bytes(paragraph_raw)
    prepared_manifest_sha = sha256_bytes(
        _canonical_json(
            {
                "raw_source_sha256": source_sha,
                "import_manifest_sha256": sha256_bytes(import_raw),
                "paragraph_manifest_sha256": paragraph_manifest_sha,
                "sample_metadata_sha256": sha256_bytes(metadata_raw),
                "sample_manifest_sha256": sha256_bytes(sample_raw),
                "cohort": cohort,
                "selected_question_ids": sorted(selected_ids),
            }
        )
    )
    manifest_payload = {
        "dataset": DATASET_NAME,
        "dataset_version": "v1.0",
        "split": "dev",
        "cohort": cohort,
        "corpus_id": corpus_id,
        "source_sha256": source_sha,
        "prepared_manifest_sha256": prepared_manifest_sha,
        "paragraph_manifest_sha256": paragraph_manifest_sha,
        "paragraphs": paragraph_manifest,
        "source_group_policy": SOURCE_GROUP_POLICY,
        "normalization_version": NORMALIZATION_VERSION,
        "chunking_profile": {"version": "chunk-v1", **profile.model_dump()},
        "embedding_identity": embedding_identity,
        "contract_version": CONTRACT_VERSION,
    }
    manifest_sha = sha256_bytes(_canonical_json(manifest_payload))
    snapshot = stable_id("snapshot", manifest_sha)

    finalized: list[PlannedParagraph] = []
    actual_chunk_manifest: list[dict[str, Any]] = []
    total_chunks = 0
    for planned in paragraph_items:
        p = planned.paragraph
        document = ExtractedDocument(
            filename=p.source_key,
            media_type="text/plain",
            file_digest=p.content_sha256,
            sections=(Section(p.text),),
        )
        generated = chunk_document(
            document, snapshot, p.document_id, profile, retrieval.max_snapshot_chunks - total_chunks
        )
        total_chunks += len(generated)
        safe_chunks: list[IndexedChunk] = []
        normalized = normalize(p.text)
        previous_end = 0
        for chunk in generated:
            if chunk.document_start < 0 or chunk.document_end > len(normalized):
                raise DatasetImportError("Chunk offsets are outside normalized canonical text")
            if normalized[chunk.document_start : chunk.document_end] != chunk.text:
                raise DatasetImportError("Chunk text does not match its canonical document offsets")
            source_span = chunk.sources[0]
            if (
                p.text[source_span.source_start_offset : source_span.source_end_offset]
                != source_span.original_text
            ):
                raise DatasetImportError(
                    "Chunk source mapping does not recover exact original text"
                )
            if source_span.source_start_offset < 0 or source_span.source_end_offset > len(p.text):
                raise DatasetImportError("Chunk original offsets are out of bounds")
            safe = chunk.model_copy(update={"source_group": source_group})
            safe_chunks.append(safe)
            actual_chunk_manifest.append(
                {
                    "source_paragraph_id": p.source_paragraph_id,
                    "chunk_id": str(safe.chunk_id),
                    "document_start": safe.document_start,
                    "document_end": safe.document_end,
                    "text_sha256": safe.text_sha256,
                    "original_start": source_span.source_start_offset,
                    "original_end": source_span.source_end_offset,
                }
            )
            previous_end = max(previous_end, chunk.document_end)
        if generated and (generated[0].document_start != 0 or previous_end != len(normalized)):
            raise DatasetImportError("Chunking does not preserve full canonical text")
        finalized.append(PlannedParagraph(p, tuple(safe_chunks)))

    canonical_map_sha = sha256_bytes(
        _canonical_json(
            {
                "manifest_sha256": manifest_sha,
                "snapshot_revision": str(snapshot),
                "source_group": str(source_group),
                "paragraphs": paragraph_manifest,
                "chunks": actual_chunk_manifest,
            }
        )
    )
    confirmation = sha256_bytes(
        _canonical_json(
            {
                "contract_version": CONTRACT_VERSION,
                "manifest_sha256": manifest_sha,
                "canonical_map_sha256": canonical_map_sha,
                "paragraph_count": len(finalized),
                "chunk_count": total_chunks,
            }
        )
    )
    possible_pairs = tuple(
        (ids[0], other)
        for ids in duplicate_text_ids.values()
        if len(ids) > 1
        for other in sorted(ids[1:])
    )
    occurrence_count = sum(len(item.paragraph.occurrences) for item in finalized)
    return ImportPlan(
        input_dir=input_dir,
        cohort=cohort,
        corpus_id=corpus_id,
        source_sha256=source_sha,
        prepared_manifest_sha256=prepared_manifest_sha,
        paragraph_manifest_sha256=paragraph_manifest_sha,
        manifest_sha256=manifest_sha,
        canonical_map_sha256=canonical_map_sha,
        confirmation_digest=confirmation,
        snapshot_revision=snapshot,
        source_group=source_group,
        chunk_profile={"version": "chunk-v1", **profile.model_dump()},
        embedding_identity=embedding_identity,
        paragraphs=tuple(finalized),
        occurrence_count=occurrence_count,
        duplicate_count=duplicates,
        possible_duplicate_pairs=possible_pairs,
    )


def _report(plan: ImportPlan) -> dict[str, Any]:
    return {
        "schema_version": "musique-staging-import-report-v1",
        "dataset": DATASET_NAME,
        "dataset_version": "v1.0",
        "split": "dev",
        "cohort": plan.cohort,
        "corpus_id": plan.corpus_id,
        "source_sha256": plan.source_sha256,
        "prepared_manifest_sha256": plan.prepared_manifest_sha256,
        "paragraph_manifest_sha256": plan.paragraph_manifest_sha256,
        "canonical_map_sha256": plan.canonical_map_sha256,
        "confirmation_digest": plan.confirmation_digest,
        "paragraph_count": len(plan.paragraphs),
        "occurrence_count": plan.occurrence_count,
        "chunk_count": plan.chunk_count,
        "source_group_policy": SOURCE_GROUP_POLICY,
        "source_group": str(plan.source_group),
        "normalization_version": NORMALIZATION_VERSION,
        "chunking_profile": plan.chunk_profile,
        "embedding_identity": plan.embedding_identity,
        "duplicate_records_collapsed": plan.duplicate_count,
        "possible_same_text_different_identity": [
            list(pair) for pair in plan.possible_duplicate_pairs
        ],
        "status": "validated",
        "graph_annotations": "not supplied; no graph facts inferred from dataset labels",
        "phase6_status": "pending",
        "experiment_ready": False,
    }


def read_only_database_check(engine: Engine, plan: ImportPlan) -> dict[str, Any]:
    """Read-only preflight; any missing schema is reported without applying a migration."""
    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        version = _require_migration_head(connection)
        existing = connection.execute(
            select(dataset_import_jobs.c.import_id, dataset_import_jobs.c.status).where(
                dataset_import_jobs.c.idempotency_key == plan.confirmation_digest
            )
        ).one_or_none()
        collisions: list[str] = []
        for start in range(0, len(plan.paragraphs), 500):
            batch = plan.paragraphs[start : start + 500]
            existing_rows = connection.execute(
                select(documents.c.source_key, documents.c.document_id).where(
                    documents.c.corpus_id == plan.corpus_id,
                    documents.c.source_key.in_([item.paragraph.source_key for item in batch]),
                )
            ).all()
            existing_keys = {row.source_key: row.document_id for row in existing_rows}
            collisions.extend(
                item.paragraph.source_paragraph_id
                for item in batch
                if item.paragraph.source_key in existing_keys
                and existing_keys[item.paragraph.source_key] != item.paragraph.document_id
            )
        if collisions:
            raise DatasetImportError(f"Canonical source-key collision: {collisions[0]}")
        return {
            "database_revision": version,
            "existing_import": None
            if existing is None
            else {"import_id": str(existing.import_id), "status": existing.status},
            "source_key_collisions": 0,
        }


def _require_migration_head(connection) -> str:
    try:
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    except Exception as exc:
        raise DatasetImportError("Database migration metadata is unavailable") from exc
    if version != "0009":
        raise DatasetImportError(f"Database migration head is {version}; expected 0009")
    return version


def require_schema_head(engine: Engine) -> str:
    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        return _require_migration_head(connection)


def _job_values(plan: ImportPlan, import_id: UUID, now: datetime) -> dict[str, Any]:
    return {
        "import_id": import_id,
        "idempotency_key": plan.confirmation_digest,
        "dataset_name": DATASET_NAME,
        "dataset_version": "v1.0",
        "split": "dev",
        "cohort": plan.cohort,
        "corpus_id": plan.corpus_id,
        "source_sha256": plan.source_sha256,
        "prepared_manifest_sha256": plan.prepared_manifest_sha256,
        "paragraph_manifest_sha256": plan.paragraph_manifest_sha256,
        "canonical_map_sha256": plan.canonical_map_sha256,
        "contract_version": CONTRACT_VERSION,
        "snapshot_revision": plan.snapshot_revision,
        "status": "staging",
        "expected_paragraphs": len(plan.paragraphs),
        "completed_paragraphs": 0,
        "expected_chunks": plan.chunk_count,
        "completed_chunks": 0,
        "vector_points": 0,
        "phase6_status": "pending",
        "audit_data": {"source_group_policy": SOURCE_GROUP_POLICY},
        "created_at": now,
        "updated_at": now,
    }


def stage_postgres(
    plan: ImportPlan, engine: Engine, *, batch_size: int = DEFAULT_BATCH_SIZE
) -> UUID:
    """Stage canonical documents/chunks with resumable, per-batch PostgreSQL transactions."""
    if batch_size < 1 or batch_size > 128:
        raise ValueError("batch_size must be in [1, 128]")
    import_id = stable_id("dataset-import", plan.confirmation_digest)
    cohort_lock = f"{DATASET_NAME}:v1.0:dev:{plan.cohort}"
    now = datetime.now(UTC)
    with engine.begin() as connection:
        connection.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": cohort_lock}
        )
        cohort_import = connection.execute(
            select(dataset_import_jobs.c.idempotency_key).where(
                dataset_import_jobs.c.dataset_name == DATASET_NAME,
                dataset_import_jobs.c.dataset_version == "v1.0",
                dataset_import_jobs.c.split == "dev",
                dataset_import_jobs.c.cohort == plan.cohort,
            )
        ).scalar_one_or_none()
        if cohort_import is not None and cohort_import != plan.confirmation_digest:
            raise DatasetImportError("Cohort is already bound to a different import manifest")
        connection.execute(
            pg_insert(snapshots)
            .values(
                snapshot_revision=plan.snapshot_revision,
                corpus_id=plan.corpus_id,
                manifest_sha256=plan.manifest_sha256,
                normalization_version=NORMALIZATION_VERSION,
                chunking_profile=plan.chunk_profile,
                published_at=None,
            )
            .on_conflict_do_nothing()
        )
        existing_snapshot = connection.execute(
            select(
                snapshots.c.manifest_sha256, snapshots.c.corpus_id, snapshots.c.published_at
            ).where(snapshots.c.snapshot_revision == plan.snapshot_revision)
        ).one()
        if (existing_snapshot.manifest_sha256, existing_snapshot.corpus_id) != (
            plan.manifest_sha256,
            plan.corpus_id,
        ):
            raise DatasetImportError("Snapshot identity conflicts with existing manifest")
        connection.execute(
            pg_insert(dataset_import_jobs)
            .values(**_job_values(plan, import_id, now))
            .on_conflict_do_nothing(index_elements=[dataset_import_jobs.c.idempotency_key])
        )
        job = (
            connection.execute(
                select(dataset_import_jobs)
                .where(dataset_import_jobs.c.idempotency_key == plan.confirmation_digest)
                .with_for_update()
            )
            .mappings()
            .one()
        )
        if (
            job["import_id"] != import_id
            or job["canonical_map_sha256"] != plan.canonical_map_sha256
        ):
            raise DatasetImportError("Import idempotency key is bound to different content")
        if job["status"] in {"quarantined", "withdrawn", "withdrawal_pending"}:
            raise DatasetImportError(f"Import cannot resume from state {job['status']}")
        if job["status"] in {
            "vectors_ready",
            "graph_synced",
            "published_pending_verification",
            "ready",
        }:
            if existing_snapshot.published_at is not None and job["status"] not in {
                "published_pending_verification",
                "ready",
            }:
                raise DatasetImportError("Published snapshot is not mutable by staging import")
            return import_id
        if existing_snapshot.published_at is not None:
            raise DatasetImportError("Published snapshot is not mutable by staging import")

    for start in range(0, len(plan.paragraphs), batch_size):
        batch = plan.paragraphs[start : start + batch_size]
        with engine.begin() as connection:
            connection.execute(
                text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
                {"key": cohort_lock},
            )
            for planned in batch:
                paragraph = planned.paragraph
                normalized_text = normalize(paragraph.text)
                connection.execute(
                    pg_insert(documents)
                    .values(
                        document_id=paragraph.document_id,
                        corpus_id=plan.corpus_id,
                        source_key=paragraph.source_key,
                    )
                    .on_conflict_do_nothing()
                )
                logical = connection.execute(
                    select(documents.c.corpus_id, documents.c.source_key, documents.c.withdrawn_at)
                    .where(documents.c.document_id == paragraph.document_id)
                    .with_for_update()
                ).one()
                if (logical.corpus_id, logical.source_key) != (
                    plan.corpus_id,
                    paragraph.source_key,
                ):
                    raise DatasetImportError("Document ID collision")
                if logical.withdrawn_at is not None:
                    raise DatasetImportError("Cannot reimport a withdrawn canonical document")
                connection.execute(
                    pg_insert(revisions)
                    .values(
                        snapshot_revision=plan.snapshot_revision,
                        document_id=paragraph.document_id,
                        corpus_id=plan.corpus_id,
                        title=paragraph.title,
                        media_type="text/plain",
                        source_group=plan.source_group,
                        source_locator=f"dataset://musique-ans/v1.0/dev/paragraph/{paragraph.source_paragraph_id}",
                        text_sha256=digest(normalized_text),
                        original_sha256=paragraph.content_sha256,
                        original_file=paragraph.text.encode("utf-8"),
                        original_text=paragraph.text,
                        normalized_text=normalized_text,
                    )
                    .on_conflict_do_nothing()
                )
                revision = connection.execute(
                    select(
                        revisions.c.title,
                        revisions.c.source_group,
                        revisions.c.text_sha256,
                        revisions.c.original_sha256,
                        revisions.c.original_text,
                        revisions.c.normalized_text,
                    ).where(
                        revisions.c.snapshot_revision == plan.snapshot_revision,
                        revisions.c.document_id == paragraph.document_id,
                    )
                ).one()
                if (
                    revision.title,
                    revision.source_group,
                    revision.text_sha256,
                    revision.original_sha256,
                    revision.original_text,
                    revision.normalized_text,
                ) != (
                    paragraph.title,
                    plan.source_group,
                    digest(normalized_text),
                    paragraph.content_sha256,
                    paragraph.text,
                    normalized_text,
                ):
                    raise DatasetImportError("Canonical revision content conflict")
                for chunk in planned.chunks:
                    row = {
                        "snapshot_revision": plan.snapshot_revision,
                        "document_id": paragraph.document_id,
                        "chunk_id": chunk.chunk_id,
                        "chunk_index": chunk.chunk_index,
                        "text": chunk.text,
                        "text_sha256": chunk.text_sha256,
                        "codepoint_length": len(chunk.text),
                        "document_start": chunk.document_start,
                        "document_end": chunk.document_end,
                        "created_at": chunk.created_at,
                        "sources": [source.model_dump(mode="json") for source in chunk.sources],
                    }
                    connection.execute(pg_insert(chunks).values(**row).on_conflict_do_nothing())
                    current = connection.execute(
                        select(
                            chunks.c.text,
                            chunks.c.text_sha256,
                            chunks.c.document_start,
                            chunks.c.document_end,
                            chunks.c.sources,
                        ).where(
                            chunks.c.snapshot_revision == plan.snapshot_revision,
                            chunks.c.document_id == paragraph.document_id,
                            chunks.c.chunk_id == chunk.chunk_id,
                        )
                    ).one()
                    if (
                        current.text,
                        current.text_sha256,
                        current.document_start,
                        current.document_end,
                        current.sources,
                    ) != (
                        chunk.text,
                        chunk.text_sha256,
                        chunk.document_start,
                        chunk.document_end,
                        row["sources"],
                    ):
                        raise DatasetImportError("Canonical chunk content conflict")
                map_row = {
                    "import_id": import_id,
                    "source_paragraph_id": paragraph.source_paragraph_id,
                    "source_key": paragraph.source_key,
                    "content_sha256": paragraph.content_sha256,
                    "title_sha256": paragraph.title_sha256,
                    "title_group_key": paragraph.title_group_key,
                    "original_char_length": len(paragraph.text),
                    "snapshot_revision": plan.snapshot_revision,
                    "document_id": paragraph.document_id,
                    "source_group": plan.source_group,
                    "source_group_policy": SOURCE_GROUP_POLICY,
                    "created_at": now,
                }
                connection.execute(
                    pg_insert(dataset_paragraph_map).values(**map_row).on_conflict_do_nothing()
                )
                mapped = connection.execute(
                    select(
                        dataset_paragraph_map.c.document_id, dataset_paragraph_map.c.content_sha256
                    ).where(
                        dataset_paragraph_map.c.import_id == import_id,
                        dataset_paragraph_map.c.source_paragraph_id
                        == paragraph.source_paragraph_id,
                    )
                ).one()
                if (mapped.document_id, mapped.content_sha256) != (
                    paragraph.document_id,
                    paragraph.content_sha256,
                ):
                    raise DatasetImportError("Paragraph map conflict")
            done_paragraphs = connection.execute(
                select(func.count())
                .select_from(dataset_paragraph_map)
                .where(dataset_paragraph_map.c.import_id == import_id)
            ).scalar_one()
            done_chunks = connection.execute(
                select(func.count())
                .select_from(chunks)
                .where(chunks.c.snapshot_revision == plan.snapshot_revision)
            ).scalar_one()
            status = (
                "staged"
                if done_paragraphs == len(plan.paragraphs) and done_chunks == plan.chunk_count
                else "staging"
            )
            connection.execute(
                update(dataset_import_jobs)
                .where(dataset_import_jobs.c.import_id == import_id)
                .values(
                    completed_paragraphs=done_paragraphs,
                    completed_chunks=done_chunks,
                    status=status,
                    updated_at=datetime.now(UTC),
                    failure_code=None,
                )
            )
    return import_id


def mark_vectors_ready(engine: Engine, import_id: UUID, vector_count: int) -> None:
    with engine.begin() as connection:
        job = connection.execute(
            select(
                dataset_import_jobs.c.expected_chunks,
                dataset_import_jobs.c.completed_chunks,
                dataset_import_jobs.c.status,
            )
            .where(dataset_import_jobs.c.import_id == import_id)
            .with_for_update()
        ).one()
        if (
            job.status not in {"staged", "vectors_ready"}
            or job.expected_chunks != job.completed_chunks
        ):
            if (
                job.status
                in {
                    "graph_synced",
                    "published_pending_verification",
                    "ready",
                }
                and vector_count == job.expected_chunks
            ):
                return
            raise DatasetImportError("PostgreSQL staging is incomplete")
        if vector_count != job.expected_chunks:
            raise DatasetImportError("Qdrant point reconciliation count mismatch")
        connection.execute(
            update(dataset_import_jobs)
            .where(dataset_import_jobs.c.import_id == import_id)
            .values(
                status="vectors_ready", vector_points=vector_count, updated_at=datetime.now(UTC)
            )
        )


def mark_failure(
    engine: Engine, import_id: UUID, failure_code: str, *, quarantine: bool = False
) -> None:
    # Store only a stable exception category, never raw input, credentials, or provider text.
    safe_code = re.sub(r"[^a-z0-9_]+", "_", failure_code.lower())[:128] or "import_failed"
    with engine.begin() as connection:
        connection.execute(
            update(dataset_import_jobs)
            .where(
                dataset_import_jobs.c.import_id == import_id,
                dataset_import_jobs.c.status.not_in(("ready", "withdrawn", "withdrawal_pending")),
            )
            .values(
                status="quarantined" if quarantine else "failed",
                failure_code=safe_code,
                updated_at=datetime.now(UTC),
            )
        )


def index_qdrant(plan: ImportPlan, client, embedding_service) -> int:
    """Idempotently reconcile one snapshot's points using the existing Qdrant payload contract."""
    from app.db.vector_store import QdrantStore

    store = QdrantStore(client, embedding_service.config)
    store.ensure_collection()
    indexed = [chunk for item in plan.paragraphs for chunk in item.chunks]
    for start in range(0, len(indexed), 128):
        batch = indexed[start : start + 128]
        expected = {store.point_id(chunk): store.payload(chunk) for chunk in batch}
        current = store.existing(batch)
        changed = [
            chunk
            for chunk in batch
            if current.get(store.point_id(chunk)) != expected[store.point_id(chunk)]
        ]
        if changed:
            vectors = embedding_service.embed_documents([chunk.text for chunk in changed])
            store.upsert(changed, vectors)
        verified = store.existing(batch)
        if any(verified.get(point_id) != payload for point_id, payload in expected.items()):
            raise DatasetImportError("Qdrant point reconciliation failed")
    return len(indexed)


def withdraw_import(
    engine: Engine,
    client,
    graph_driver,
    import_id: UUID,
    confirmation_digest: str,
) -> None:
    """Logically withdraw using persisted mappings; raw dataset files are not required."""
    from app.db.document_store import DocumentStore
    from app.db.graph_store import GraphProjectionStore
    from app.db.vector_store import QdrantStore

    with engine.begin() as connection:
        job = connection.execute(
            select(
                dataset_import_jobs.c.status,
                dataset_import_jobs.c.snapshot_revision,
                dataset_import_jobs.c.idempotency_key,
            )
            .where(dataset_import_jobs.c.import_id == import_id)
            .with_for_update()
        ).one_or_none()
        if job is None:
            raise DatasetImportError("Unknown import ID")
        if confirmation_digest != job.idempotency_key:
            raise DatasetImportError("Withdrawal confirmation digest does not match the import")
        if job.status == "withdrawn":
            return
        snapshot_revision = job.snapshot_revision
        document_ids = (
            connection.execute(
                select(dataset_paragraph_map.c.document_id)
                .where(dataset_paragraph_map.c.import_id == import_id)
                .order_by(dataset_paragraph_map.c.document_id)
            )
            .scalars()
            .all()
        )
        if not document_ids:
            raise DatasetImportError("Import has no canonical paragraph mappings")
        connection.execute(
            update(dataset_import_jobs)
            .where(dataset_import_jobs.c.import_id == import_id)
            .values(status="withdrawal_pending", updated_at=datetime.now(UTC))
        )

    document_store = DocumentStore(engine)
    for document_id in sorted(set(document_ids), key=str):
        if not document_store.withdraw(document_id):
            raise DatasetImportError("Canonical document is missing during withdrawal")

    qdrant = QdrantStore(client, RetrievalSettings().embedding)
    for document_id in sorted(set(document_ids), key=str):
        qdrant.delete_document(document_id)
    for document_id in sorted(set(document_ids), key=str):
        document_store.finish_cleanup(document_id)

    graph = GraphProjectionStore(graph_driver, engine)
    if graph.pending(snapshot=snapshot_revision, limit=1):
        if not graph.available:
            raise DatasetImportError(
                "Graph deactivation events require configured Neo4j synchronization"
            )
        for _ in range(100):
            _, failed = graph.synchronize(snapshot=snapshot_revision, limit=100)
            if failed:
                raise DatasetImportError("Neo4j graph deactivation is incomplete; retry withdrawal")
            if not graph.pending(snapshot=snapshot_revision, limit=1):
                break
        if graph.pending(snapshot=snapshot_revision, limit=1):
            raise DatasetImportError("Neo4j graph deactivation remains pending")
    with engine.begin() as connection:
        connection.execute(
            update(dataset_import_jobs)
            .where(dataset_import_jobs.c.import_id == import_id)
            .values(
                status="withdrawn", withdrawn_at=datetime.now(UTC), updated_at=datetime.now(UTC)
            )
        )


def write_audit_artifacts(plan: ImportPlan, import_id: UUID, report_dir: Path) -> Path:
    """Write local canonical mapping and label-free occurrence sidecar after staging."""
    report_dir.mkdir(parents=True, exist_ok=True)
    canonical_path = report_dir / f"{import_id}.canonical-map.jsonl"
    occurrence_path = report_dir / f"{import_id}.occurrences.jsonl"
    report_path = report_dir / f"{import_id}.report.json"
    canonical_rows = []
    occurrence_rows: list[dict[str, Any]] = []
    for item in plan.paragraphs:
        paragraph = item.paragraph
        canonical_rows.append(
            {
                "schema_version": "musique-canonical-map-v1",
                "dataset": DATASET_NAME,
                "dataset_version": "v1.0",
                "split": "dev",
                "source_dataset_sha256": plan.source_sha256,
                "source_paragraph_id": paragraph.source_paragraph_id,
                "source_text_sha256": paragraph.content_sha256,
                "title_sha256": paragraph.title_sha256,
                "source_key": paragraph.source_key,
                "source_locator": f"dataset://musique-ans/v1.0/dev/paragraph/{paragraph.source_paragraph_id}",
                "original_paragraph_offsets": {"start": 0, "end": len(paragraph.text)},
                "offset_unit": "Unicode code points in exact paragraph_text",
                "snapshot_revision": None,
                "document_id": str(paragraph.document_id),
                "document_revision_key": None,
                "source_group": str(plan.source_group),
                "source_group_policy": SOURCE_GROUP_POLICY,
                "chunks": [
                    {
                        "chunk_id": str(chunk.chunk_id),
                        "document_start": chunk.document_start,
                        "document_end": chunk.document_end,
                        "text_sha256": chunk.text_sha256,
                        "original_start": chunk.sources[0].source_start_offset,
                        "original_end": chunk.sources[0].source_end_offset,
                    }
                    for chunk in item.chunks
                ],
            }
        )
        occurrence_rows.extend(
            {
                "schema_version": "musique-occurrence-map-v1",
                "cohort": plan.cohort,
                "occurrence_id": occurrence.occurrence_id,
                "question_id": occurrence.question_id,
                "source_paragraph_id": paragraph.source_paragraph_id,
                "document_id": str(paragraph.document_id),
                "original_paragraph_index": occurrence.original_paragraph_index,
            }
            for occurrence in paragraph.occurrences
        )
    _write_idempotent(
        canonical_path,
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in canonical_rows
        ).encode("utf-8"),
    )
    _write_idempotent(
        occurrence_path,
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in occurrence_rows
        ).encode("utf-8"),
    )
    report = _report(plan)
    report["import_id"] = str(import_id)
    report["status"] = "vectors_ready"
    report["experiment_ready"] = False
    report["snapshot_revision"] = None  # Not disclosed before graph/Phase 6 readiness.
    report["canonical_map_file"] = canonical_path.name
    report["occurrence_sidecar_file"] = occurrence_path.name
    report["report_file"] = report_path.name
    _write_idempotent(
        report_path,
        (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"),
    )
    return report_path


def _write_idempotent(path: Path, data: bytes) -> None:
    if path.exists():
        if path.read_bytes() != data:
            raise DatasetImportError(f"Existing audit artifact conflicts: {path.name}")
        return
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()
