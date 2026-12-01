# Phase 7 validation report

**Date:** 2026-12-01  
**Status:** Phase 7 implementation and local validation complete; Phase 8 has not started.

## 1. Repository audit

Phase 1–6 research records and implementation were reviewed and preserved. Phase 4 retrieval uses
`RetrievalService`; Phase 5 graph access uses `GraphQueryService` and its PostgreSQL-authoritative
relation evidence; Phase 6 provides relation-level source-span verification and evidence assessment.
No query-to-hop planner or Phase 8 answer generator exists in earlier phases.

## 2. Phase 2 mathematical mapping

The original Phase 2 definition `s_t=(q,E_t,G_t,V_t,C_t,B_t)` is preserved. `RuntimeState` and the
typed `AGRAControllerState` map each component directly. Phase 7's `ANSWER` means answer-ready
handoff only. Phase 8 must generate the grounded draft, verify citations at claim level, and perform
the final release gate. No Phase 2 research file was edited.

## 3. State model

Typed query, evidence, graph, verification, sufficiency, budget, iteration, and execution trace
contracts are implemented. Unknown values remain null. Retrieval references are deduplicated by
canonical snapshot/document/chunk/span intervals and capped at the configured evidence-state limit.
No-plan requests remain unable to pass the complete-witness gate.

## 4. Action space

Implemented dense, sparse, hybrid, graph expansion, relation verification, reassessment, answer
ready, and abstain actions. Existing Phase 4–6 services are reused. `AGRAActionPolicy` defines the
policy extension interface; `RuleBasedAGRAPolicy` is the deterministic baseline.

## 5. Policy and sufficiency

The deterministic baseline prioritizes a current passing witness, budget exhaustion, Mode B pending
verification, stale assessment, bounded graph expansion, and then legal text routes in a fixed
fallback order. Sufficiency reports per-obligation coverage, canonical references, source diversity,
verification counts, contradiction/uncertainty, missing requirements, thresholds, and rationale.
The configured 0.8 sufficiency and 0.2 uncertainty thresholds are uncalibrated experimental
parameters. No benchmark evidence supports performance or superiority claims.

## 6. Stopping and abstention

Mode B answer readiness requires one complete compatible witness, each required relation and source
constraint, verified source support, no unresolved contradiction, and configured sufficiency. Mode
A is marked `disabled_ablation` and does not consult Phase 6 verdicts. Without a supplied valid plan,
the controller can retrieve but always abstains when its action budget ends.

## 7. Budget model

Defaults: 8 iterations, 2 dense, 2 sparse, 2 hybrid, 3 graph expansions, 10 verification calls,
graph depth 2, and 20 results per action. Hard caps and elapsed time limits are configurable.
Hybrid reserves one dense, one sparse, and one hybrid call. Every failed nonterminal action consumes
its reservation and one iteration. Elapsed time is measured and checked between synchronous
actions; an in-flight call cannot currently be cancelled. Token and monetary cost remain unknown.

## 8. Execution trace and persistence

`AGRAExecutionTrace` records initial/final state, every iteration's before/after snapshots, action
parameters, outputs, budgets, errors, and terminal rationale. Migration `0005` and the PostgreSQL
`agra_runs` store persist the validated request and trace references, not full source documents.
The immediate handoff may include Phase 6 exact-source results; those source texts are not copied to
the persisted trace.

## 9. API

Implemented `POST /api/v1/agra/run`, `POST /api/v1/agra/replay`, paginated history, run summary,
trace, configuration, and health routes. OpenAPI route registration is covered by a test.
Replay uses recorded canonical retrieval references and graph assertion IDs against the same
snapshot. Single replay reports `replay_exact=false` because verification and timing are recomputed.
Paired replay compares emitted candidate streams and reports `candidate_stream_matched`; only a
matched pair qualifies for controlled ablation analysis. Replay span rehydration has deterministic
unit coverage; live API paired replay against project services was not exercised end to end.

## 10. Mode A / Mode B and evaluation protocol

The controller supports both modes and the replay endpoint reports action and stopping differences.
An experiment configuration and manifest template are provided for MuSiQue, 2WikiMultiHopQA, and
HotpotQA fullwiki. Dataset-specific canonical relation-to-span annotations are still required.
Benchmark adapters and executions are not implemented; no experiment or benchmark score is claimed.

## 11. Files added or changed

- Added typed AGRA contracts, config, policy, budget ledger, witness assessor, runtime state, and
  controller under `apps/api/app/`.
- Added `/api/v1/agra` routes and PostgreSQL run-history storage.
- Added migration `infrastructure/migrations/versions/0005_add_agra_runs.py`.
- Added Phase 7 architecture and research protocol documents plus experiment templates.
- Updated `apps/api/app/main.py` and `apps/api/app/models/documents.py` to register the new service
  and table metadata.
- No Phase 1–6 research or implementation file was modified.

## 12. Unit and integration test results

Command: `apps/api/.venv/Scripts/pytest.exe apps/api/tests`  
Result: **66 passed** on Windows, Python 3.12.14. This includes AGRA contracts, policy, budget,
assessment, controller, recorded-observation replay, API registration, plus existing retrieval, graph, verification, and health
tests. These are local automated tests; this command did not exercise the controller end to end
against Docker-backed PostgreSQL/Neo4j/Qdrant services.

## 13. Ruff and mypy

Command: `apps/api/.venv/Scripts/ruff.exe check` over all Phase 7 Python files and migration.  
Result: **All checks passed**.  
Command: `apps/api/.venv/Scripts/mypy.exe apps/api/app`  
Result: **Success: no issues found in 53 source files**.

## 14. Migration validation

Command: `apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini upgrade head --sql`  
Result: SQL generation completed through revision `0005`, including `agra_runs` and both indexes.
The live development PostgreSQL migration also completed: `alembic upgrade head` followed by
`alembic current` reported `0005 (head)`.

## 15. Windows validation

The API and test suite ran with the repository's Windows virtual environment and Python 3.12.14.
The test suite completed successfully. Browser-rendered connectivity still requires manual browser
verification; the running Docker API image was not rebuilt as part of local source validation.

## 16. Known limitations

- Exclude a pair from controlled analysis unless replay reports identical candidate streams.
- No dataset annotation adapter or executed benchmark.
- No in-flight cancellation for a synchronous action that exceeds elapsed time.
- Thresholds are uncalibrated and need development-set selection before held-out experiments.
- Source verification remains relation-level and does not certify an arbitrary generated answer.
- Planner/validator identity/version is caller metadata; no authentication registry is implemented.
- Optional token and operational cost measurements are null when backend metrics are unavailable.

## 17. Deferred work

Dataset adapters and annotation validation, hosted CI, Git metadata validation, and optional
MLflow/AI extras remain pending as
applicable. Previously recorded outstanding items remain: manual browser verification of rendered
connectivity; Git metadata and hosted CI validation; optional MLflow/AI extras only if required.
These items do not block Phase 7 local validation.

## 18. Phase 8 boundary

Phase 8 may consume the handoff to produce grounded answer text, check every factual claim against
canonical citations, and run final answer release validation. Phase 8 is not implemented or started
here. No automatic continuation into Phase 8 occurred.
