"""Local CLI for human MuSiQue annotation and independent review."""

import argparse
import json
import shutil
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import musique_annotations as pilot

KINDS = ("paragraph_review", "span", "entity", "relation", "plan", "disagreement")
SEED = (
    "input_hashes.json",
    "questions.json",
    "paragraph_tasks.json",
    "blind_context.json",
    "annotation.v1.schema.json",
    "reviewers.v1.schema.json",
)


def records(work):
    result = {}
    for kind in KINDS:
        for line in (work / f"{kind}.jsonl").read_text(encoding="utf-8-sig").split("\n"):
            if line.strip():
                row = pilot.Annotation.validate_json(line)
                if row.kind != kind or row.annotation_id in result:
                    raise ValueError("Duplicate annotation ID or wrong ledger")
                result[row.annotation_id] = row
    return result


def reviewers(work):
    rows = pilot.Reviewers.validate_json((work / "reviewers.json").read_text(encoding="utf-8-sig"))
    result = {row.reviewer_id: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate reviewer ID")
    return result


def encode(rows):
    return "".join(row.model_dump_json() + "\n" for row in rows).encode("utf-8")


def create(work, people, rows=()):
    work.mkdir(parents=True, exist_ok=False)
    for name in SEED:
        shutil.copyfile(pilot.WORK / name, work / name)
    pilot.write(work / "reviewers.json", [row.model_dump() for row in people])
    for kind in KINDS:
        (work / f"{kind}.jsonl").write_bytes(encode(row for row in rows if row.kind == kind))


def merge(work, sources):
    people, combined = {}, {}
    for source in sources:
        if (source / "input_hashes.json").read_bytes() != (
            pilot.WORK / "input_hashes.json"
        ).read_bytes():
            raise ValueError("Submission belongs to a different input manifest")
        for key, row in reviewers(source).items():
            if key in people and people[key] != row:
                raise ValueError(f"Conflicting reviewer metadata for {key}")
            people[key] = row
        for key, row in records(source).items():
            if key in combined:
                raise ValueError(f"Duplicate annotation ID across submissions: {key}")
            if row.reviewer_id not in people:
                raise ValueError(f"Missing author metadata for {key}")
            combined[key] = row
    create(work, people.values(), list(combined.values()))


@contextmanager
def lock(work):
    path = work / ".review-write.lock"
    with path.open("x"):
        pass
    try:
        yield
    finally:
        path.unlink()


def replace(path, data):
    temporary = path.with_name(f".{uuid4()}.tmp")
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def save(work, actor, payload, *, decision=None, notes=None, status=None):
    with lock(work):
        people = reviewers(work)
        if actor not in people:
            raise ValueError("Register the acting reviewer first")
        current = records(work)
        if decision is None:
            payload = dict(payload)
            _, paragraphs, _ = pilot.inputs()
            source = paragraphs[payload["paragraph_id"]]
            provenance = {
                "source_sha256": source["source_dataset_sha256"],
                "paragraph_sha256": source["content_sha256"],
            }
            if "provenance" in payload and payload["provenance"] != provenance:
                raise ValueError("Supplied provenance differs from the original paragraph")
            payload.update(
                schema_version="musique-human-pilot-v1",
                dataset="musique-ans",
                dataset_version="v1.0",
                reviewer_id=actor,
                status="draft",
                reviews=[],
                provenance=provenance,
            )
            payload.setdefault("annotation_id", uuid4())
            payload["created_at"] = datetime.now(UTC)
            row = pilot.Annotation.validate_python(payload)
            if row.annotation_id in current:
                raise ValueError("Duplicate annotation ID")
            if row.kind == "disagreement" and people[actor].role != "adjudicator":
                raise ValueError("Register as an adjudicator to record a resolution")
        else:
            original = current[UUID(payload)]
            if original.reviewer_id == actor:
                raise ValueError("An author cannot review their own record")
            if original.status != "draft":
                raise ValueError("Review decisions apply to drafts; use a new record for revisions")
            if (decision, status) not in {
                ("accept", "approved"),
                ("accept", "draft"),
                ("revise", "draft"),
                ("reject", "rejected"),
            }:
                raise ValueError("Decision and status do not match")
            previous = [review for review in original.reviews if review.reviewer_id == actor]
            if previous:
                if decision != "reject" or previous[0].decision != "revise":
                    raise ValueError("Reviewer already decided on this draft")
                notes = f"{notes}\nPrevious revision request: {previous[0].notes}"
            review = pilot.Review(
                reviewer_id=actor, decision=decision, notes=notes, created_at=datetime.now(UTC)
            )
            row = original.model_copy(
                update={
                    "reviews": [*(r for r in original.reviews if r.reviewer_id != actor), review],
                    "status": status,
                }
            )
        current[row.annotation_id] = row
        name = f"{row.kind}.jsonl"
        data = encode(item for item in current.values() if item.kind == row.kind)
        result = pilot.validate(work, {name: data})
        relevant = [error for error in result["errors"] if error.startswith(str(row.annotation_id))]
        if any("Input manifest" in error for error in result["errors"]):
            raise ValueError("Input manifest changed")
        if relevant:
            raise ValueError("\n".join(relevant))
        replace(work / name, data)
        return row.annotation_id


def exact_excerpt(source, start, end):
    if not 0 <= start < end <= len(source):
        raise ValueError("Offsets must be an ordered half-open interval within original_text")
    return {"start": start, "end": end, "quote": source[start:end]}


def progress(questions, paragraphs, rows):
    return {
        label: {
            status: sorted(
                {getattr(row, field) for row in rows if row.kind == kind and row.status == status}
            )
            for status in ("draft", "approved", "rejected")
        }
        | {
            "total": len(tasks),
            "unstarted": sorted(
                tasks.keys() - {getattr(row, field) for row in rows if row.kind == kind}
            ),
        }
        for label, tasks, field, kind in (
            ("questions", questions, "question_id", "plan"),
            ("paragraphs", paragraphs, "paragraph_id", "paragraph_review"),
        )
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for action in ("init", "register"):
        command = sub.add_parser(action)
        command.add_argument("reviewer")
        command.add_argument("guidelines")
        command.add_argument("--role", choices=("annotator", "adjudicator"), default="annotator")
    sub.add_parser("questions")
    sub.add_parser("progress")
    listed = sub.add_parser("records")
    listed.add_argument("--question")
    question = sub.add_parser("question")
    question.add_argument("id")
    paragraph = sub.add_parser("paragraph")
    paragraph.add_argument("id")
    quote = sub.add_parser("quote")
    quote.add_argument("id")
    quote.add_argument("start", type=int)
    quote.add_argument("end", type=int)
    find = sub.add_parser("find")
    find.add_argument("id")
    find.add_argument("quote")
    draft = sub.add_parser("save")
    draft.add_argument("reviewer")
    draft.add_argument("payload", type=Path)
    review = sub.add_parser("review")
    review.add_argument("reviewer")
    review.add_argument("id")
    review.add_argument("decision", choices=("accept", "revise", "reject"))
    review.add_argument("notes")
    review.add_argument("--status", required=True, choices=("draft", "approved", "rejected"))
    consolidate = sub.add_parser("merge")
    consolidate.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    work = args.workspace
    try:
        if args.command in {"init", "register"}:
            person = pilot.Reviewer(
                reviewer_id=args.reviewer, guideline_version=args.guidelines, role=args.role
            )
            if args.command == "init":
                create(work, [person])
            else:
                with lock(work):
                    people = reviewers(work)
                    if person.reviewer_id in people:
                        raise ValueError("Reviewer already registered")
                    people[person.reviewer_id] = person
                    replace(
                        work / "reviewers.json", pilot.Reviewers.dump_json(list(people.values()))
                    )
            return
        if args.command == "merge":
            merge(work, args.sources)
            return
        if args.command == "save":
            print(save(work, args.reviewer, json.loads(args.payload.read_bytes())))
            return
        if args.command == "review":
            print(
                save(
                    work,
                    args.reviewer,
                    args.id,
                    decision=args.decision,
                    notes=args.notes,
                    status=args.status,
                )
            )
            return
        questions, paragraphs, occurrences = pilot.inputs()
        if args.command == "questions":
            output = questions
        elif args.command == "question":
            output = {
                "question": questions[args.id],
                "candidates": [
                    {"index": index, "paragraph_id": pid, "title": paragraphs[pid]["title"]}
                    for index, pid in sorted(occurrences[args.id])
                ],
            }
        elif args.command == "find":
            source = paragraphs[args.id]["original_text"]
            if not args.quote:
                raise ValueError("Enter a nonempty exact quote")
            output = [
                exact_excerpt(source, start, start + len(args.quote))
                for start in range(len(source))
                if source.startswith(args.quote, start)
            ]
        elif args.command in {"paragraph", "quote"}:
            row = paragraphs[args.id]
            output = (
                exact_excerpt(row["original_text"], args.start, args.end)
                if args.command == "quote"
                else {field: row[field] for field in ("title", "original_text", "content_sha256")}
            )
        elif args.command == "records":
            output = [
                row.model_dump(mode="json")
                for row in records(work).values()
                if args.question is None or row.question_id == args.question
            ]
        else:
            output = progress(questions, paragraphs, list(records(work).values()))
        print(json.dumps(output, indent=2))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
