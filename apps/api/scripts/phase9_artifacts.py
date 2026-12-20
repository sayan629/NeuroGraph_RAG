"""Record supplied experiment observations or export an existing immutable run."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.phase9 import (  # noqa: E402
    create_run_artifact,
    export_run,
    validate_experiment_configuration,
)


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError(f"Expected an object at {path}:{line_number}")
                rows.append(value)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    record = subparsers.add_parser("record", help="persist supplied raw per-example observations")
    record.add_argument("config", type=Path, help="JSON frozen run configuration")
    record.add_argument("observations", type=Path, help="JSONL raw per-example results")
    record.add_argument("output_dir", type=Path)
    record.add_argument("--status", choices=("completed", "partial", "failed"), default="completed")

    export = subparsers.add_parser("export", help="export an existing immutable run")
    export.add_argument("run", type=Path)
    export.add_argument("--csv", type=Path)
    export.add_argument("--markdown", type=Path)
    args = parser.parse_args()

    if args.command == "record":
        config = json.loads(args.config.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("Configuration must be a JSON object")
        validate_experiment_configuration(config)
        run_path = create_run_artifact(
            args.output_dir, config, _load_jsonl(args.observations), args.status
        )
        print(run_path)
    else:
        export_run(args.run, csv_path=args.csv, markdown_path=args.markdown)


if __name__ == "__main__":
    main()
