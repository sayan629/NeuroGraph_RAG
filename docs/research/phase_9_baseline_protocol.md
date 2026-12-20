# Phase 9 Baseline Protocol

The Phase 1 baseline methods and references remain in
[`research/baseline_methods.md`](../../research/baseline_methods.md). The registry below specifies
the intended adapter and current fidelity; a “project implementation” label is not a published
method reproduction.

| ID | System | Intended adapter and fidelity | Current limitation |
|---|---|---|---|
| E1 | Fixed Dense RAG | Phase 4 dense retrieval, adapted. | Requires versioned corpus/index, fixed prompt/generator, and dataset relevance mapping. |
| E2 | Hybrid Dense + BM25 RAG | Phase 4 hybrid retrieval, adapted. | Same requirements as E1 plus frozen hybrid weights/config. |
| E3 | Graph-based retrieval | Phase 5 graph retrieval, adapted. | Requires graph snapshot, entity/edge mapping and matched budgets. |
| E4 | Evidence-based adaptive stopping | Existing project policy can be used only as a clearly named proxy until comparator is frozen. | No approved exact HALT/global-sufficiency reproduction adapter. Do not call it faithful. |
| E5 | Evidence verification | Phase 6 verifier, adapted. | Requires adjudicated source-span labels; no labels presently available. |
| E6 | AGRA without source-span verification | Phase 7 Mode A paired replay; project implementation. | Only recorded observations; no live benchmark adapter end-to-end validation. |
| E7 | AGRA with source-span verification | Phase 7 Mode B paired replay; project implementation. | Same as E6; verifier configuration/version must be frozen and recorded. |

No E1–E7 benchmark service adapter or result is claimed by the Phase 9 readiness code. The Phase 9
contracts inventory is not a baseline runner. Any future runnable arm must bind the same question,
corpus snapshot, candidate pool, query plan, generation model/prompt, budget, seed, and usage-metering
rules. Record any unavailable component, warning, failure, or timeout. Do not fill gaps using paper
scores or synthetic fixtures.

## E6/E7 controlled replay

Use `POST /api/v1/agra/replay` and retain complete raw response data, retrieval actions, final
decision, evidence/citation outputs, operation counts, latency, and verifier settings. Pair eligibility
requires Phase 7's positive `candidate_stream_matched` result plus the same snapshot, budgets and
supplied query plan; the candidate evidence and graph assertion identifiers must be equal. Record
explicit `snapshot_match`, `budget_match`, and `query_plan_match` booleans alongside the Phase 7
candidate-stream result; an absent field is unreported and makes the pair ineligible. Record
attempted/eligible/excluded counts and exact exclusion reasons. Excluded pairs remain in artifacts
and are not included in matched effect estimates. The existing endpoint's live integration with
project services has not been validated end to end.
