"""Offline preparation and validation for the MuSiQue human annotation pilot."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

ROOT = Path(__file__).resolve().parents[3] / "data/benchmarks/musique/v1.0"
WORK = ROOT / "annotations/smoke_20"
SOURCE_SHA = "15fa63794d18a94ce12411aca6e2327e65b6e83b0b1490efab3f1962e48abf3b"
INPUTS = (
    "manifests/dev_smoke_20.jsonl",
    "paragraphs/paragraphs.jsonl",
    "../../../../research/datasets/raw/musique_ans_v1.0_dev.jsonl",
)
Label = Literal["SUPPORTED", "CONTRADICTED", "INSUFFICIENT", "UNCERTAIN", "SOURCE_UNAVAILABLE"]
Name = Annotated[str, Field(min_length=1, pattern=r"\S")]
Hash = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(Strict):
    source_sha256: Hash
    paragraph_sha256: Hash


class Reviewer(Strict):
    reviewer_id: Name
    guideline_version: Name
    role: Literal["annotator", "adjudicator"]


class Review(Strict):
    reviewer_id: Name
    decision: Literal["accept", "revise", "reject"]
    notes: Name
    created_at: AwareDatetime


class Record(Strict):
    schema_version: Literal["musique-human-pilot-v1"]
    dataset: Literal["musique-ans"]
    dataset_version: Literal["v1.0"]
    annotation_id: UUID
    question_id: Name
    paragraph_id: Name
    reviewer_id: Name
    created_at: AwareDatetime
    status: Literal["draft", "approved", "rejected"]
    provenance: Source
    reviews: list[Review] = Field(default_factory=list)


class Quote(Strict):
    start: int = Field(ge=0, strict=True)
    end: int = Field(gt=0, strict=True)
    quote: Name


class Span(Record):
    kind: Literal["span"]
    claim_key: Name
    reasoning_step: Name
    classification: Label
    excerpt: Quote | None


class Entity(Record):
    kind: Literal["entity"]
    entity_key: Name
    entity_type: Name
    aliases: list[Name]
    mention: Quote


class Relation(Record):
    kind: Literal["relation"]
    subject_id: UUID
    predicate: Name
    object_id: UUID
    qualifiers: dict[str, str]
    span_ids: list[UUID] = Field(min_length=1)
    uncertainty: Name
    conflict_notes: Name


class Hop(Strict):
    step: Name
    entities: list[Name] = Field(min_length=1)
    required_relations: list[Name] = Field(min_length=1)
    evidence_requirements: list[Name] = Field(min_length=1)
    candidate_paragraph_ids: list[Name] = Field(min_length=1)
    span_ids: list[UUID]


class Plan(Record):
    kind: Literal["plan"]
    paths: list[Annotated[list[Hop], Field(min_length=1)]] = Field(min_length=1)
    uncertainty: Name


class ParagraphReview(Record):
    kind: Literal["paragraph_review"]
    outcome: Literal["candidates_recorded", "no_candidate", "uncertain"]
    notes: Name


class Disagreement(Record):
    kind: Literal["disagreement"]
    record_ids: list[UUID] = Field(min_length=2)
    resolution: Name
    retained_ids: list[UUID]


Annotation = TypeAdapter(
    Annotated[
        Span | Entity | Relation | Plan | ParagraphReview | Disagreement,
        Field(discriminator="kind"),
    ]
)
Reviewers = TypeAdapter(list[Reviewer])


def read_lines(path):
    return [json.loads(line) for line in path.read_bytes().split(b"\n") if line.strip()]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inputs():
    if sha((ROOT / INPUTS[2]).read_bytes()) != SOURCE_SHA:
        raise ValueError("Raw source hash differs from the audited release")
    questions = {r["example"]["id"]: r["example"]["question"] for r in read_lines(ROOT / INPUTS[0])}
    paragraphs = {}
    occurrences = defaultdict(list)
    for row in read_lines(ROOT / INPUTS[1]):
        pid = row["source_paragraph_id"]
        for occurrence in row["occurrences"]:
            qid = occurrence["question_id"]
            if qid in questions:
                paragraphs[pid] = row
                occurrences[qid].append((occurrence["original_paragraph_index"], pid))
    if (len(questions), len(paragraphs), sum(map(len, occurrences.values()))) != (20, 391, 400):
        raise ValueError("Unexpected smoke manifest coverage")
    return questions, paragraphs, occurrences


def write(path, value, *, replace=False):
    with path.open("w" if replace else "x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def prepare():
    questions, paragraphs, occurrences = inputs()
    WORK.mkdir(parents=True, exist_ok=False)
    write(WORK / "input_hashes.json", {name: sha((ROOT / name).read_bytes()) for name in INPUTS})
    for name, adapter in (("annotation", Annotation), ("reviewers", Reviewers)):
        write(
            WORK / f"{name}.v1.schema.json",
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                **adapter.json_schema(),
            },
        )
    write(WORK / "reviewers.json", [])
    for kind in ("plan", "paragraph_review", "span", "entity", "relation", "disagreement"):
        (WORK / f"{kind}.jsonl").touch(exist_ok=False)
    write(
        WORK / "questions.json",
        [
            {
                "task_id": str(uuid5(NAMESPACE_URL, f"musique:v1:smoke20:plan:{qid}")),
                "question_id": qid,
                "question": question,
                "status": "pending",
                "candidate_occurrences": sorted(occurrences[qid]),
                "proposed_paths": [],
            }
            for qid, question in questions.items()
        ],
    )
    write(
        WORK / "paragraph_tasks.json",
        [
            {
                "paragraph_id": pid,
                "status": "pending",
                "provenance": {
                    "source_sha256": row["source_dataset_sha256"],
                    "paragraph_sha256": row["content_sha256"],
                },
                "question_ids": [
                    qid for qid, refs in occurrences.items() if pid in {p for _, p in refs}
                ],
            }
            for pid, row in sorted(paragraphs.items())
        ],
    )
    write(
        WORK / "blind_context.json",
        [
            {
                "paragraph_id": pid,
                "title": row["title"],
                "original_text": row["original_text"],
                "paragraph_sha256": row["content_sha256"],
            }
            for pid, row in sorted(paragraphs.items())
        ],
    )


def validate(work=None, overrides=None):
    work = WORK if work is None else work
    overrides = overrides or {}

    def read(name):
        return overrides[name] if name in overrides else (work / name).read_bytes()

    questions, paragraphs, occurrences = inputs()
    errors = []
    pending = []
    pinned = json.loads(read("input_hashes.json"))
    if pinned != {name: sha((ROOT / name).read_bytes()) for name in INPUTS}:
        errors.append("Input manifest digest changed")
    reviewer_rows = Reviewers.validate_json(read("reviewers.json").decode("utf-8-sig"))
    reviewers = {r.reviewer_id: r for r in reviewer_rows}
    if len(reviewers) != len(reviewer_rows):
        errors.append("Duplicate reviewer ID")
    if not reviewers:
        pending.append("Reviewer metadata missing")
    records = {}
    for kind in ("plan", "paragraph_review", "span", "entity", "relation", "disagreement"):
        for line_number, line in enumerate(
            read(f"{kind}.jsonl").decode("utf-8-sig").split("\n"), 1
        ):
            if not line.strip():
                continue
            try:
                record = Annotation.validate_json(line)
            except ValidationError as exc:
                errors.append(f"{kind}:{line_number} schema errors: {exc.error_count()}")
                continue
            if record.kind != kind or record.annotation_id in records:
                errors.append(f"{kind}:{line_number} wrong record kind or duplicate ID")
                continue
            records[record.annotation_id] = record

    approved_plans = defaultdict(list)
    approved_paragraphs = set()
    claims = defaultdict(list)
    resolved = set()
    for key, record in records.items():

        def check(condition, message, *, key=key):
            if not condition:
                errors.append(f"{key} {message}")

        qid, pid = record.question_id, record.paragraph_id
        candidates = {pid_ for _, pid_ in occurrences.get(qid, [])}
        row = paragraphs.get(pid)
        check(qid in questions and pid in candidates, "unknown question/paragraph occurrence")
        if row:
            source = row["original_text"]
            check(
                record.provenance.paragraph_sha256
                == row["content_sha256"]
                == sha(source.encode("utf-8")),
                "paragraph hash mismatch",
            )
            check(
                record.provenance.source_sha256 == row["source_dataset_sha256"] == SOURCE_SHA,
                "source dataset hash mismatch",
            )
            quote = (
                record.excerpt
                if isinstance(record, Span)
                else (record.mention if isinstance(record, Entity) else None)
            )
            if quote:
                check(0 <= quote.start < quote.end <= len(source), "invalid original offsets")
                check(source[quote.start : quote.end] == quote.quote, "quote differs from source")
        check(record.reviewer_id in reviewers, "author metadata missing")
        review_ids = {r.reviewer_id for r in record.reviews}
        check(
            len(review_ids) == len(record.reviews)
            and review_ids <= reviewers.keys()
            and record.reviewer_id not in review_ids,
            "invalid independent reviewer metadata",
        )
        check(
            all(r.created_at >= record.created_at for r in record.reviews), "review predates record"
        )
        approved = record.status == "approved"
        if record.status == "draft":
            pending.append(f"{key} awaits review")
        elif approved:
            check(
                bool(record.reviews) and all(r.decision == "accept" for r in record.reviews),
                "approval requires independent acceptance of this version",
            )
        else:
            check(any(r.decision == "reject" for r in record.reviews), "rejection lacks review")

        def evidence(span_id, allowed, *, qid=qid, approved=approved):
            span = records.get(span_id)
            return (
                isinstance(span, Span)
                and span.question_id == qid
                and span.paragraph_id in allowed
                and (
                    not approved
                    or (span.status == "approved" and span.classification == "SUPPORTED")
                )
            )

        if isinstance(record, Span):
            check(
                (record.excerpt is None) == (record.classification == "SOURCE_UNAVAILABLE"),
                "only unavailable sources may omit a quote",
            )
            if record.status != "rejected":
                claims[qid, record.claim_key].append(record)
        elif isinstance(record, Plan):
            if approved:
                approved_plans[qid].append(key)
            for path in record.paths:
                for hop in path:
                    allowed = set(hop.candidate_paragraph_ids)
                    check(allowed <= candidates, "invalid hop candidate")
                    check(
                        (not approved or bool(hop.span_ids))
                        and len(set(hop.span_ids)) == len(hop.span_ids)
                        and all(evidence(s, allowed) for s in hop.span_ids),
                        "missing or invalid hop evidence",
                    )
        elif isinstance(record, Relation):
            for entity_id in (record.subject_id, record.object_id):
                entity = records.get(entity_id)
                check(
                    isinstance(entity, Entity)
                    and entity.question_id == qid
                    and entity.paragraph_id == pid
                    and (not approved or entity.status == "approved"),
                    "invalid relation entity",
                )
            check(
                len(set(record.span_ids)) == len(record.span_ids)
                and all(evidence(s, {pid}) for s in record.span_ids),
                "invalid relation evidence",
            )
        elif isinstance(record, ParagraphReview) and approved:
            approved_paragraphs.add(pid)
        elif isinstance(record, Disagreement):
            targets = [records.get(r) for r in record.record_ids]
            valid = (
                len(set(record.record_ids)) == len(targets)
                and all(
                    r is not None and not isinstance(r, Disagreement) and r.question_id == qid
                    for r in targets
                )
                and set(record.retained_ids) <= set(record.record_ids)
            )
            check(valid, "invalid disagreement references")
            if valid and approved:
                check(
                    record.reviewer_id in reviewers
                    and reviewers[record.reviewer_id].role == "adjudicator"
                    and all(r.reviewer_id != record.reviewer_id for r in targets),
                    "resolution requires a separate adjudicator",
                )
                check(
                    all(
                        r.status
                        == ("approved" if r.annotation_id in record.retained_ids else "rejected")
                        for r in targets
                    ),
                    "resolution and final record decisions differ",
                )
                resolved.update(record.record_ids)

    for claim, spans in claims.items():
        unresolved = {r.classification for r in spans if r.annotation_id not in resolved}
        if {"SUPPORTED", "CONTRADICTED"} <= unresolved:
            errors.append(f"Unresolved contradictory evidence for {claim}")
    for qid in questions:
        if not approved_plans[qid]:
            pending.append(f"{qid} missing approved plan")
        elif len(approved_plans[qid]) != 1:
            errors.append(f"{qid} has competing approved plans; merge alternatives into paths")
    pending.extend(
        f"{pid} missing approved paragraph review"
        for pid in sorted(paragraphs.keys() - approved_paragraphs)
    )
    return {
        "valid": not errors,
        "complete": not errors and not pending,
        "errors": errors,
        "pending": pending,
        "records": len(records),
        "question_tasks": len(questions),
        "paragraph_tasks": len(paragraphs),
        "agreement": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "validate"))
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--workspace", type=Path, default=WORK)
    args = parser.parse_args()
    if args.command == "prepare":
        if args.workspace != WORK:
            parser.error("prepare uses the fixed pilot workspace")
        prepare()
        return 0
    try:
        result = validate(args.workspace)
    except (ValueError, OSError) as exc:
        result = {"valid": False, "complete": False, "errors": [type(exc).__name__]}
    write(args.workspace / "validation_report.json", result, replace=True)
    print(json.dumps({k: v for k, v in result.items() if k not in {"errors", "pending"}}))
    return int(not result["valid"] or (args.require_complete and not result["complete"]))


if __name__ == "__main__":
    raise SystemExit(main())
