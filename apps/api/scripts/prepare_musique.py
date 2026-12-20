"""Local-only MuSiQue dataset preparation commands; never downloads or connects to a database."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.services.musique_preparation import (  # noqa: E402
    DatasetPreparationError,
    export_import_manifest,
    inspect_dataset,
    prepare_dataset,
    verify_prepared_output,
)


def _add_dataset_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--input", type=Path, required=True, help="Local MuSiQue JSONL file")
    parser.add_argument(
        "--dataset-version", default="unspecified", help="Pinned dataset release/version label"
    )
    parser.add_argument(
        "--forbidden-ids",
        type=Path,
        help="Optional JSONL or one-ID-per-line list of IDs from excluded splits",
    )
    parser.add_argument(
        "--assert-dev-split",
        action="store_true",
        help="Assert development split only after independently confirming the local source",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate and prepare local MuSiQue answerable development JSONL."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate and write an inspection report")
    _add_dataset_options(validate)
    validate.add_argument("--output-dir", type=Path, required=True)

    prepare = subparsers.add_parser(
        "prepare", help="Create deterministic sample and provenance files"
    )
    _add_dataset_options(prepare)
    prepare.add_argument("--output-dir", type=Path, required=True)
    prepare.add_argument("--sample-size", type=int, default=500)
    prepare.add_argument("--seed", type=int, default=42)

    export = subparsers.add_parser(
        "export-import", help="Export a DB-free paragraph import manifest"
    )
    export.add_argument("--paragraph-manifest", type=Path, required=True)
    export.add_argument("--output", type=Path, required=True)

    verify = subparsers.add_parser("verify", help="Verify prepared file hashes and relationships")
    verify.add_argument("--input", type=Path, required=True)
    verify.add_argument("--output-dir", type=Path, required=True)
    verify.add_argument("--forbidden-ids", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            inspection = inspect_dataset(
                args.input,
                dataset_version=args.dataset_version,
                forbidden_ids_path=args.forbidden_ids,
                assert_dev_split=args.assert_dev_split,
            )
            report_path = args.output_dir / "reports" / "validation_report.json"
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(
                json.dumps(inspection.report, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(json.dumps({"report": str(report_path), "eligible": len(inspection.eligible)}))
            return 0
        if args.command == "prepare":
            outputs = prepare_dataset(
                args.input,
                args.output_dir,
                sample_size=args.sample_size,
                seed=args.seed,
                dataset_version=args.dataset_version,
                forbidden_ids_path=args.forbidden_ids,
                assert_dev_split=args.assert_dev_split,
            )
            print(json.dumps({key: str(path) for key, path in outputs.items()}, indent=2))
            return 0
        if args.command == "export-import":
            count = export_import_manifest(args.paragraph_manifest, args.output)
            print(json.dumps({"output": str(args.output), "paragraph_count": count}))
            return 0
        result = verify_prepared_output(
            args.input, args.output_dir, forbidden_ids_path=args.forbidden_ids
        )
        print(json.dumps(result, indent=2))
        return 0
    except (DatasetPreparationError, FileNotFoundError, UnicodeDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
