# Phase 7 AGRA Controller Design

## Status

The user approved the architecture decisions on 2026-12-01. The Phase 7 implementation and local validation are complete. The Phase 1–6 records and implementation remain unchanged.

## Repository audit

The repository is a Python 3.12/FastAPI application with Pydantic v2 contracts, SQLAlchemy Core, Alembic, and PostgreSQL as the authoritative store. Qdrant is the dense-vector projection; Neo4j is the bounded graph traversal projection. Services are created in `apps/api/app/main.py` and exposed through dependency-injected API routers. There is no query decomposition, answer-generation, final citation-check, policy execution, AGRA run persistence, or AGRA trace API yet.

Audited the Phase 1 literature review, research questions, hypotheses, dataset and baseline definitions, research design, risks, metrics and experiment protocol; the Phase 2 mathematical formulation, state/actions, provenance verification, sufficiency, policy, budgets/objective, pseudocode, stopping rules and validation plan; the Phase 3 system architecture and validation; the Phase 4 retrieval implementation, canonical provenance and validation; the Phase 5 graph schema, build/query services, provenance and validation; and the Phase 6 source resolver, verifier, aggregation, API, evaluation protocol and validation.

Existing reusable service surfaces:

- `RetrievalService.search(method, SearchRequest)` dispatches existing `dense`, `sparse`, or `hybrid` retrieval and returns canonical `RetrievalHit` records. Hybrid already falls back to sparse with a warning when dense search is unavailable.
- `GraphQueryService.list_entities` and `traverse` return only published, active graph entities/relations and re-resolve relation provenance through PostgreSQL. Traversal is configured with a maximum depth and bounded result count. It requires a real existing entity UUID as its seed.
- `VerificationService.verify_relation(assertion_id, idempotency_key=...)` checks every stored Phase 5 evidence reference for a real assertion and returns the Phase 6 aggregate. It persists each individual verification and relation assessment in PostgreSQL. The Phase 6 lexical result is heuristic, has no calibrated score, and is specific to stored graph assertions.
- `assess_relation` is deterministic, and exposes separate support, contradiction, uncertainty, provenance, coverage and source-group features.
- `GraphRelation` and `RelationEvidence` preserve existing assertion and evidence identifiers with the canonical source tuple. `source_span_id` remains only the Phase 5 deterministic alias.

There is no project-wide authentication middleware. The AGRA API would follow existing behavior, disclose no credentials, use strict input caps, and return bounded traces.

## Phase 2 mathematical mapping

The runtime state follows the Phase 2 tuple `s_t=(q,E_t,G_t,V_t,C_t,B_t)` and its bounded controller memory `(t,x_t,H_t,F_t,L_t,Y_t,omega_t)`. Typed contracts will expose query/snapshot identity, ranked canonical evidence, discovered entities and relation assertion IDs, verification references, derived coverage/sufficiency features, remaining per-resource budget, attempted-work keys, failures, and the action history. Unknown features remain `null`; they are never silently converted to zero.

The selected reference policy is deterministic conditional on its recorded state, frozen configuration, and stable tie order. It applies the Phase 2 legal-action mask before policy priorities. It prefers terminal release when eligible; then necessary verification of already available spans; then a useful rerank/reassessment; then an initial text route; then bounded graph expansion from real corroborated seeds; then targeted alternate-channel search. It abstains if no useful legal action remains. It blocks identical action keys within an evidence epoch, but an observed zero-gain action does not prove every other route is exhausted.

The evidence gate will retain Phase 2's single-witness requirement: complete mandatory-obligation coverage with compatible bindings, no relied-upon graph edge lacking a supported original-source verdict in the verification-enabled arm, no unresolved material contradiction, and the configured minimum-hop/relevance/uncertainty gate. Any maximum across candidate witnesses is telemetry only; it cannot be combined with coverage from a different witness. The deterministic score and thresholds are experimental heuristics, not probabilities. Phase 2 defines no calibrated default threshold; configuration must label defaults as development-tuning parameters and evaluation must lock them before held-out runs.

For the required no-source-verification ablation, the provenance-verdict gate is deliberately disabled and labeled `disabled_ablation`; this arm uses the same plan completeness, candidate coverage, binding, relevance proxy, graph candidates, and budgets, while it does not read Phase 6 verdicts. It cannot establish the full Phase 2 provenance gate and is an ablation arm, not an eligible production release. Phase 8 remains responsible for the original full release gate.

The budget is a componentwise hard envelope with an iteration horizon. Dense, sparse, hybrid, graph expansion, and verification have separate call limits; hybrid reserves dense and sparse allowance. Graph depth and traversal result count are capped. Elapsed time is measured and checked between actions; current synchronous backends cannot be forcibly cancelled by the controller, so a single action can overrun the requested elapsed-time limit. Tokens and monetary cost remain `null` because backends do not expose reliable measurements. A weighted Phase 2 cost scalar is not implemented without configured reference scales and weights. Each failed operation consumes a round. Terminal serialization is bounded.

## Planned state and actions

State contracts will separate `AGRAQueryState`, evidence, graph, verification, coverage/sufficiency, budget, iteration, and execution trace. Query complexity uses only reproducible request/query features and available retrieval feedback. Where no reliable query plan exists, the state reports `plan_status=unavailable`; it does not infer a gold hop count. To support valid answer-readiness assessment, callers or dataset adapters may provide bounded typed candidate plans/obligations. These are runtime inputs, never gold evaluation labels.

Actions are typed as `DENSE_RETRIEVE`, `SPARSE_RETRIEVE`, `HYBRID_RETRIEVE`, `GRAPH_EXPAND`, `VERIFY_EVIDENCE`, `REASSESS_EVIDENCE`, and terminal `ANSWER` or `ABSTAIN`. Action records preserve parameters, status, timestamps, canonical result references, budget reservation/debit and safe error data. Retrieval scores, Phase 5 extraction confidence and Phase 6 relation support remain separate signals. No relation or source identifiers are synthesized.

The controller has `without_source_verification` and `with_source_verification` modes. Both use the same snapshot, retrieval and graph implementations, query inputs, candidate caps, tie order, graph access, and per-operation budgets. Mode A does not read Phase 6 verdicts when selecting actions or assessing readiness. Mode B uses Phase 6 results for the same discovered assertion IDs. Paired replay rehydrates recorded canonical retrieval spans and graph assertion IDs from the source run and feeds those observations into both modes. The API compares the emitted candidate streams and marks whether they match. Verification calls are separately charged and use the current Phase 6 configuration.

## Evidence sufficiency and stopping

Sufficiency is a structured result, not an opaque score. It will include witness/plan references, per-obligation evidence coverage, query relevance inputs, verified graph-edge status, provenance validity, contradiction and uncertainty flags, unsupported obligations, thresholds/configuration version and an explanation. Relation-only evidence assessment is not promoted to a query-level entailment judgment. A retrieval hit can establish candidate availability and relevance, but a high similarity score alone cannot satisfy a required relation.

`ANSWER` is eligible only if the configured evidence gate passes for one witness and all relied-upon graph relations pass the Phase 6 source check in the enabled mode. Otherwise the controller retrieves when a useful legal action and budget remain, and abstains when the gate fails and no such action remains. Each terminal result carries a stable reason code and all applicable reason flags. Budget exhaustion never counts as sufficiency. Contradiction, uncertain support, unavailable provenance, no plan, exhausted routes, timeout and iteration/resource exhaustion are separately represented.

## Retrieval budget and cost accounting

Hard limits are deterministic counters: controller rounds, dense calls, sparse calls, hybrid calls, graph expansions, verification operations, graph depth, and per-action candidate/result caps. Each action records its reservation and measured duration. Hybrid reserves dense and sparse allowance. A failed action advances the horizon. Optional elapsed time is measured with a monotonic clock and checked between actions; synchronous calls are not cancelled mid-operation. Token and monetary cost remain `null`. The Phase 2 weighted cost scalar remains unimplemented until reference scales and weights are configured.

## Persistence and API plan

A new additive Alembic revision `0005` after head `0004` persists the validated request and bounded state/action trace with canonical references, mode/policy/configuration versions, budget snapshots, and final decision/reason. PostgreSQL remains authoritative. Trace rows store references and assessments, not source/document text or credentials. Paired replay returns its same-snapshot/budget scope and compares candidate stream identity.

Planned endpoints:

- `POST /api/v1/agra/run`
- `POST /api/v1/agra/replay`
- `GET /api/v1/agra/runs/{run_id}`
- `GET /api/v1/agra/runs`
- `GET /api/v1/agra/runs/{run_id}/trace`
- `GET /api/v1/agra/config`
- `GET /api/v1/agra/health`

Run/history results will be paginated or hard-capped. Inputs will bound query length, plans, seed IDs, top-k, graph depth, iteration count, per-action calls and wall time. Health will identify required PostgreSQL, vector and graph dependency availability without returning connection details.

## Experimental comparison and evaluation

Mode A versus Mode B is the primary ablation. A paired replay holds query, snapshot, candidate observations, action availability/order, hard budgets, retriever/graph versions and all non-verification policy parameters constant; only the decision-visible verification state changes. A live comparison uses matched limits and the same backends but is labeled interactive because action sequences can expose different later candidates.

The evaluation protocol and experiment template define decision rates, continuation and abstention reasons, retrieval and verification calls, graph expansions, evidence/relation coverage, provenance and contradiction exposure, and measured latency. Dataset annotation adapters remain unimplemented. MuSiQue, 2WikiMultiHopQA and HotpotQA require relation-to-span labels and alternative-chain annotations. No benchmark results or superiority claims are made; no learned policy or reinforcement-learning training is included.

## Failure handling and scope

Retrieval and graph service errors become trace events and cannot create evidence. Partial hybrid fallback preserves the existing warning. A failed verification remains uncertain/unavailable under Phase 6 semantics and never adds support. Repeated work is blocked by canonical action keys. Every exception is converted to bounded structured trace data without credentials or document bodies. PostgreSQL is authoritative for run history; Qdrant and Neo4j remain projections.

Phase 7 will implement only the adaptive controller, source-verification ablation, trace, API and evaluation scaffolding. It will not generate final answer text, train a learned policy, or claim empirical effectiveness. The future Phase 8 adapter can consume an answer-ready witness and perform draft generation plus the Phase 2 release/citation gate.

## Approved mapping: Phase 2 answer contract and Phase 7 handoff

The audit found a contract boundary that required a decision before coding:

- Phase 2 `state_action_definition.md` defines the `ANSWER` terminal as returning previously verified answer text with claim-level source references. `stopping_and_abstention.md` further requires a current checked draft and a final release gate over each factual claim and citation.
- Phase 7 explicitly prohibits final LLM answer generation and assigns grounded answer generation to Phase 8. Phase 1–6 currently provide no draft generator or final claim/citation checker. Phase 6 verifies stored graph assertion evidence; it does not certify a generated answer or arbitrary query-to-hop claim.

Approved resolution: Phase 7 terminal `ANSWER` means **answer-ready handoff**, not a generated answer. It returns the qualifying complete witness and plan, canonical qualifying evidence/citation references, Phase 6 source-span verification results, relation and per-witness sufficiency features, contradiction and uncertainty assessments, configuration and decision rationale. It contains no natural-language answer text. The API labels the result `decision="ANSWER"` and `decision_stage="answer_ready"` so consumers cannot mistake it for final release.

This mapping preserves the Phase 2 mathematical definitions and gates. Phase 7 evaluates the same single-witness pre-draft eligibility conditions (`K=1`, no unsupported relied-upon graph edge, no unresolved material conflict, configured `M·L·(1-U)` threshold and uncertainty ceiling). Its `ANSWER` is the handoff that says the pre-draft gate passed. Phase 8 must still generate a draft, validate every claim against the witness, verify exact citation membership and support, re-run the release gate for the draft and only then return final answer text. A Phase 7 `ANSWER` is therefore not equivalent to the Phase 2 final release event; it is the explicit controller-to-Phase-8 boundary. The Phase 2 source files remain normative and are not edited.

A second related interface gap is that Phases 1–6 have no query-to-obligation planner. Approved behavior: accept an externally supplied, structurally validated, bounded query-to-hop plan that retains its required entities, directed relations, qualifiers and evidence requirements. The plan is bound to the request's snapshot and its provenance/version metadata is recorded. The API validates structure and snapshot consistency; validator identity/version are caller-supplied metadata, not cryptographically authenticated. If no valid plan is supplied, state records `plan_status=unavailable`; retrieval may continue under budget, but the complete-witness gate cannot pass, and the controller abstains when the budget is exhausted. No gold labels are admitted to runtime state and no missing obligation is fabricated.

No conflict was found in canonical provenance identity or Phase 6 relation verification persistence; AGRA references existing assertion/evidence IDs without modifying those contracts. Phase 7 does not synthesize relation, evidence, document, snapshot, chunk, or source-span IDs.

## Approved implementation constraints

1. `ANSWER` is an answer-ready handoff containing the full qualifying evidence and audit material above; it never contains generated answer text.
2. Phase 8 owns grounded answer generation, claim-level citation verification and final answer release. This mapping does not rewrite Phase 2's mathematical definition.
3. Query-to-hop requirements are accepted only through a bounded, structurally validated external plan. Required entities, relations, qualifiers and evidence constraints are preserved.
4. Without a valid plan, the controller can retrieve but cannot pass complete-witness sufficiency; it abstains on budget exhaustion.
5. The approved choices are represented in the schema contracts before orchestration code is written.
