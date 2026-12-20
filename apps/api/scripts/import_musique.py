"""Local-only MuSiQue staging importer. It never publishes a snapshot or runs experiments."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from uuid import UUID

API_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = API_ROOT.parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.config import Settings  # noqa: E402
from app.db.connections import Connections  # noqa: E402
from app.services.dataset_import import (  # noqa: E402
    DatasetImportError,
    build_import_plan,
    index_qdrant,
    mark_failure,
    mark_vectors_ready,
    read_only_database_check,
    require_schema_head,
    stage_postgres,
    withdraw_import,
    write_audit_artifacts,
)
from app.services.documents import stable_id  # noqa: E402
from app.services.embeddings import SentenceTransformerEmbeddings  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stage canonical MuSiQue paragraph records safely")
    subparsers = parser.add_subparsers(dest="command", required=True)
    preflight = subparsers.add_parser("preflight", help="Validate local artifacts without writes")
    preflight.add_argument("--input", type=Path, required=True, help="Prepared v1.0 artifact root")
    preflight.add_argument(
        "--source",
        type=Path,
        default=REPOSITORY_ROOT / "research/datasets/raw/musique_ans_v1.0_dev.jsonl",
    )
    preflight.add_argument("--cohort", required=True)
    preflight.add_argument("--dry-run", action="store_true", required=True)
    preflight.add_argument(
        "--check-db", action="store_true", help="Add read-only PostgreSQL checks"
    )

    apply = subparsers.add_parser("import", help="Stage PostgreSQL and Qdrant records")
    apply.add_argument("--input", type=Path, required=True)
    apply.add_argument(
        "--source",
        type=Path,
        default=REPOSITORY_ROOT / "research/datasets/raw/musique_ans_v1.0_dev.jsonl",
    )
    apply.add_argument("--cohort", required=True)
    apply.add_argument("--apply", action="store_true", required=True)
    apply.add_argument("--confirm-import", required=True, help="Exact digest from preflight")
    apply.add_argument("--batch-size", type=int, default=128)
    apply.add_argument("--report-dir", type=Path)

    withdraw = subparsers.add_parser("withdraw", help="Logically withdraw an imported cohort")
    withdraw.add_argument("--import-id", required=True)
    withdraw.add_argument("--confirm-import", required=True)
    return parser


def _summary(plan) -> dict:
    return {
        "status": "validated",
        "dataset": "musique-ans",
        "dataset_version": "v1.0",
        "split": "dev",
        "cohort": plan.cohort,
        "source_sha256": plan.source_sha256,
        "prepared_manifest_sha256": plan.prepared_manifest_sha256,
        "canonical_map_sha256": plan.canonical_map_sha256,
        "paragraph_count": len(plan.paragraphs),
        "occurrence_count": plan.occurrence_count,
        "chunk_count": plan.chunk_count,
        "source_group_policy": "musique-unknown-origin-v1",
        "duplicate_records_collapsed": plan.duplicate_count,
        "possible_same_text_different_identity": len(plan.possible_duplicate_pairs),
        "confirmation_digest": plan.confirmation_digest,
        "snapshot_revision": "withheld until experiment readiness",
        "phase6_status": "pending",
        "experiment_ready": False,
    }


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "withdraw":
            import_id = UUID(args.import_id)
            settings = Settings()
            if settings.database_url is None or settings.qdrant_url is None:
                raise DatasetImportError("DATABASE_URL and QDRANT_URL are required for withdrawal")
            from sqlalchemy import create_engine
            from sqlalchemy.engine import make_url

            engine = create_engine(
                make_url(settings.database_url.get_secret_value()), pool_pre_ping=True
            )
            resources = Connections(settings)
            try:
                require_schema_head(engine)
                withdraw_import(
                    engine,
                    resources.qdrant,
                    resources.neo4j_driver,
                    import_id,
                    args.confirm_import,
                )
                print(json.dumps({"import_id": str(import_id), "status": "withdrawn"}, indent=2))
                return 0
            finally:
                resources.close()
                engine.dispose()

        plan = build_import_plan(args.input, cohort=args.cohort, source_path=args.source)
        if args.command == "preflight":
            output = _summary(plan)
            if args.check_db:
                settings = Settings()
                if settings.database_url is None:
                    raise DatasetImportError("DATABASE_URL is required for --check-db")
                from sqlalchemy import create_engine
                from sqlalchemy.engine import make_url

                engine = create_engine(
                    make_url(settings.database_url.get_secret_value()), pool_pre_ping=True
                )
                try:
                    output["database"] = read_only_database_check(engine, plan)
                finally:
                    engine.dispose()
            print(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2))
            return 0

        if args.confirm_import != plan.confirmation_digest:
            raise DatasetImportError("Confirmation digest is missing or stale")
        settings = Settings()
        if settings.database_url is None or settings.qdrant_url is None:
            raise DatasetImportError("DATABASE_URL and QDRANT_URL are required for writes")

        from sqlalchemy import create_engine
        from sqlalchemy.engine import make_url

        engine = create_engine(
            make_url(settings.database_url.get_secret_value()), pool_pre_ping=True
        )
        resources = Connections(settings)
        import_id = None
        try:
            # This check is read-only. No write occurs unless the live migration is already 0009.
            read_only_database_check(engine, plan)
            if not args.apply:
                raise DatasetImportError("Explicit --apply is required")
            if not 1 <= args.batch_size <= 128:
                raise DatasetImportError("--batch-size must be between 1 and 128")
            import_id = stable_id("dataset-import", plan.confirmation_digest)
            try:
                stage_postgres(plan, engine, batch_size=args.batch_size)
                from app.core.retrieval_config import RetrievalSettings

                embedding = SentenceTransformerEmbeddings(RetrievalSettings().embedding)
                vector_count = index_qdrant(plan, resources.qdrant, embedding)
                mark_vectors_ready(engine, import_id, vector_count)
            except Exception as exc:
                mark_failure(
                    engine,
                    import_id,
                    type(exc).__name__,
                    quarantine=isinstance(exc, DatasetImportError),
                )
                raise
            report_dir = args.report_dir or (args.input / "import_reports")
            report_path = write_audit_artifacts(plan, import_id, report_dir)
            print(
                json.dumps(
                    {
                        "import_id": str(import_id),
                        "status": "vectors_ready",
                        "paragraph_count": len(plan.paragraphs),
                        "chunk_count": plan.chunk_count,
                        "report": str(report_path),
                        "snapshot_revision": "withheld until graph and Phase 6 readiness",
                        "experiment_ready": False,
                    },
                    sort_keys=True,
                    indent=2,
                )
            )
            return 0
        finally:
            resources.close()
            engine.dispose()
    except (DatasetImportError, FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        # Driver exception strings can include deployment details; expose only the class.
        print(f"Error: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
