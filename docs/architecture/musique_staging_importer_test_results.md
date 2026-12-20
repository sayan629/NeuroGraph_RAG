# MuSiQue Staging Importer — Phase 9.4 Test Results

## Automated checks

| Check | Result |
|---|---|
| Focused importer suite: `python -m pytest tests/test_dataset_import.py -q` | **10 passed** |
| API suite (includes Phase 4–8 regressions): `python -m pytest tests -q` | **101 passed** |
| Ruff: `python -m ruff check app tests` | **Passed** |
| Formatting: `python -m ruff format --check app tests` | **Passed; 81 files already formatted** |
| Mypy on importer: `python -m mypy app/services/dataset_import.py` | **Passed** |
| Mypy on full app and tests: `python -m mypy app tests` | **Failed with 75 existing errors in other Phase 4–8 tests/contracts** |
| Alembic history | **Passed; `0009` is the head and follows `0008`** |
| Alembic offline upgrade SQL `0008:0009` | **Passed; SQL generated** |
| Alembic offline downgrade SQL `0009:0008` | **Passed; SQL generated** |
| `git diff --check` | **Passed** |

The full-suite mypy failures are concentrated in existing type-incomplete test fixtures and contracts in `test_agra_contracts.py`, `test_verification_core.py`, `test_graph_core.py`, `test_agra_replay.py`, `test_agra_controller.py`, `test_health.py`, and `test_answers_api.py`. The importer service and its tests introduce no mypy errors.

## New and strengthened coverage

- Exact Unicode text/hash retention and chunk-to-original source spans across chunk boundaries.
- Evaluation fields excluded from generated sidecars and vector payloads.
- Duplicate JSON object keys, unexpected import fields, changed paragraph content, changed raw source digest, and missing source rejection.
- Repeated paragraph occurrences collapse to one canonical paragraph with stable occurrence references.
- Qdrant partial upsert failure followed by deterministic retry and exact payload reconciliation.
- Withdrawal uses document-scoped cleanup against every NeuroGraph Qdrant collection, excluding unrelated collections.
- Snapshot revision and document-revision identity are withheld in the staging canonical-map artifact.
- Cohort uniqueness is declared in model metadata; staging lifecycle code has no publish, Phase 6, or graph synchronization calls.

## Not executed

- No PostgreSQL server was opened. No migration was applied to any database. Migration checks used Alembic history and offline SQL generation only.
- No Qdrant, Neo4j, Redis, or application service container was started or modified.
- No dataset import, benchmark run, Groq/provider call, E6/E7 experiment, snapshot publication, or Phase 6 verification was executed.
- No production-scale MuSiQue dry run was repeated as part of Phase 9.4.

## Isolated integration test still required

Yes. The next safe validation step is an isolated disposable PostgreSQL database plus isolated Qdrant and Neo4j services. It should cover real migration upgrade/downgrade, schema constraints, concurrent same-cohort imports, batch rollback/retry, Qdrant partial indexing and collection-wide withdrawal, graph-outbox deactivation, and historical citation preservation. The integration environment must not reuse the user’s research/development database or service endpoints.

## Safety confirmation

No benchmark data was imported. Migration `0009` was not applied. No live PostgreSQL, Qdrant, or Neo4j data was accessed or changed. No paid provider was called. Phase 8 gates were not changed, and Phase 10 was not started.
