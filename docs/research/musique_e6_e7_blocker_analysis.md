# MuSiQue E6/E7 Compatibility and Blocker Analysis

**Status:** E6/E7 execution is not ready. The isolated synthetic contract and focused conformance
suite have been implemented and tested within the approved boundary; see the test record near the
end of this document. Overall Phase 8 gate equivalence is **NOT DEMONSTRATED** and E6/E7 remain
blocked. Phase 8 and all production application behavior remain unchanged.

## Intended comparison

- **E6 / Mode A:** Phase 7 AGRA with relation-level Phase 6 source verification disabled.
- **E7 / Mode B:** the same Phase 7 controller with Phase 6 source-span/relation verification enabled.

If both arms use Phase 8, the estimand must be described precisely: the incremental effect of Phase 7
source verification on adaptive retrieval/stopping and evidence qualification **under a common Phase
8 canonical citation and claim-verification gate**. E6 cannot be described as operating without any
source-span handling if Phase 8 still resolves every cited span and validates claims against it.
Alternatively, evaluate Phase 7 only and do not claim final-answer or citation-release outcomes.

## Concrete Phase 8 Mode A blockers

`AnswerHandoffValidator.validate()` in `apps/api/app/services/answer_pipeline.py` contains several
independent checks:

1. `AnswerSettings.allow_ablation_handoff` defaults to false, exported as
   `ANSWER_ALLOW_ABLATION_HANDOFF=false`; Mode A is rejected unless the flag is changed.
2. Even if that flag is enabled, the validator then unconditionally requires
   `handoff.source_verification_status == "enabled"`. Phase 7 Mode A reports its disabled-ablation
   status, so it still fails.
3. `require_verified_phase7_handoff` defaults to true. For each qualifying evidence reference, Phase
   8 requires a persisted Phase 6 result. Mode A has no such results for the ablation.
4. Where there is no Phase 6 classification, the current validator labels the evidence
   `INSUFFICIENT`; the normal Phase 8 claim planner excludes evidence that does not pass its
   qualification gates. Disabling only `ANSWER_REQUIRE_VERIFIED_PHASE7_HANDOFF` would not bypass
   checks 2 or 4 and would not make the Mode A arm valid.

Therefore toggling `ANSWER_ALLOW_ABLATION_HANDOFF` (or both current settings) is not a tested or
sufficient compatibility method. Do not change Phase 8 policy or settings for a benchmark based on
this audit.

## Experiment-only Mode A adapter design — owner-approved in principle; synthetic work later authorized

**Owner decision (2026-12-03):** Option B is approved in principle: design a separately governed,
experiment-only adapter to evaluate the Phase 7 AGRA handoff when relation-level Phase 6 source
verification is disabled. The original decision authorized design only. A later 2026-12-03 owner
decision separately authorized only isolated synthetic implementation/tests under the boundary in
the final section; it does not authorize a production path, real data, real experiment, answer
release, ingestion, or Phase 10.

### Causal boundary and experiment interpretation

Mode A disables Phase 6 relation/source verification **inside the Phase 7 controller**. It must not
be reported as a system that performs no source checking if downstream Phase 8 processing performs
canonical source resolution, Phase 6 evidence checks, or claim/citation verification. The proposed
comparison is the effect of Phase 7's use of relation-level verification on retrieval, stopping,
evidence qualification, and downstream answer outcomes under the same downstream Phase 8 gates.
Mode B uses the Phase 6 verification results during Phase 7; Mode A does not. If Mode A results are
passed to Phase 8, any verification Phase 8 requires must occur after the Phase 7 run and must not
feed back into or mutate that run.

**Owner decision (2026-12-03):** Both arms may undergo actual post-controller Phase 6 source
verification as a common downstream Phase 8 stage, approved in principle for design only. Mode A's
original Phase 7 status remains `disabled_ablation`. The post-controller verification must be a
separate event and may not relabel the original run or fabricate evidence. The causal interpretation
is therefore the effect of using Phase 6 verification inside the Phase 7 controller, with both arms
receiving a common actual verification stage afterward. The final estimand and denominator remain
unapproved.

### Adapter boundary and input contract

The proposed adapter is a separate, default-disabled research service/CLI, inaccessible through the
normal answer-generation endpoint. It accepts only a frozen E6/E7 experiment manifest and a
persisted Phase 7 run ID. It must not accept caller-supplied evidence text, fabricated verification
records, or an arbitrary run selected outside the manifest.

Before processing, it must validate, without rewriting the source run:

- experiment registration, frozen arm/configuration identity, and allowlisted adapter version;
- `AGRAExecutionRequest` and each `AGRAQueryPlan` via their existing validated persisted forms;
- `AGRARunResponse` and persisted `AGRAAnswerReadyHandoff` identity, schema, complete-witness,
  plan/snapshot, relation/assertion bindings, evidence/citation reference equality, and decision;
- exact run/query/snapshot/plan/budget identity and matched candidate stream for the registered pair;
- the Mode A status explicitly as `disabled_ablation` (or an explicit Phase 7 abstention), never
  rewritten as Phase 7 verification enabled.

The Phase 7 contracts are in `apps/api/app/schemas/agra.py`; storage/replay is in
`apps/api/app/db/agra_store.py`. The adapter must retain the original run/handoff as immutable input
and link all derived records to its run UUID.

### Separate verification and release fields

The current Phase 8 `AnswerHandoffValidator.validate()` rejects Mode A: it checks the ablation flag,
requires `handoff.source_verification_status == "enabled"`, and by default requires persisted
Phase 6 results for every qualifying evidence reference. If a referenced result is absent, evidence
is `INSUFFICIENT` and excluded from claim planning. The existing validator reads Phase 6 result IDs
stored with the Phase 7 handoff; it has no separate post-controller verification-event input. The
normal validator therefore cannot consume the approved-in-principle two-stage record as-is, and no
compatibility has been demonstrated. Changing either environment setting is not an approved
solution.

A future adapter contract must keep these fields separate for **each arm and each relevant evidence
or claim**. These are proposed field names/semantics, not existing schema fields:

| Separate field | Required content | Fail-closed rule |
|---|---|---|
| `phase7.source_verification_status` | Exact original Phase 7 enum/status, including `disabled_ablation` for Mode A; original run ID and immutable handoff reference. | Missing, inconsistent, or rewritten status invalidates the attempt. |
| `post_controller_phase6_verification` | Separate event ID; verifier/configuration version; timestamp; per-evidence result ID, classification, and exact run/query/snapshot/assertion/evidence/span binding. | Missing or mismatched result, or any required relation/evidence not accepted under the existing Phase 6 rules, prevents downstream eligibility. No synthetic `SUPPORTED` result. |
| `canonical_source_validation` | Per-reference canonical snapshot/document/chunk/span resolution, exact offsets/text/hash checks, source lifecycle status, and validation result. | Any absent, withdrawn, mismatched, or invalid source reference prevents release. |
| `claim_level_citation_verification` | Per-claim and per-citation IDs, exact cited span, verifier/version, result, coverage, and explanation; preserve exclusions and uncertainty. | Missing/failed required claim or citation check prevents release under the existing Phase 8 rules. |
| `final_answer_release_eligibility` | Derived outcome and reason: eligible only after every required check passes; otherwise non-releasable/abstained/invalid. Include the exact policy/configuration version. | Default deny. This field cannot override any upstream failure or alter Phase 8 thresholds. |

Post-controller Phase 6 verification must run independently for both E6 and E7 after their Phase 7
controller run. For E7 this is a distinct common-stage event even if Phase 7 already has verification
results. The event must use the approved verifier and preserve its actual outcome. It must not feed
back into, mutate, or be represented as having influenced the completed Phase 7 run. Phase 8
canonical resolution, generation, claim/citation checks, abstention, and release restrictions remain
common and unchanged. If Phase 7 abstains and produces no evidence references, there is no evidence
to verify: the request's event ID is null, the abstention remains a valid observed outcome, answer
release is `abstained`, and generation does not run. For a Phase 7 `ANSWER`, a missing event blocks
eligibility.

### Proposed exact contract schemas (not implemented)

The following closed schemas are a design proposal, not current Pydantic models or accepted API
contracts. Unknown fields are rejected. IDs point to persisted records; callers cannot submit raw
source text, a verification classification, a canonical-source pass, claim-verification results,
or release eligibility.

```text
ExperimentValidationRequestV1 {
  schema_version: "e6e7-validation-request-v1",
  experiment_id: UUID,
  pair_id: UUID,
  arm: "E6" | "E7",
  frozen_manifest_sha256: lowercase_hex_SHA256,
  phase7_run_id: UUID,
  post_controller_verification_event_id: UUID | null,
  idempotency_key: string_1_to_128_chars
}

ExperimentValidationResultV1 {
  schema_version: "e6e7-validation-result-v1",
  validation_id: UUID,
  experiment_id: UUID,
  pair_id: UUID,
  arm: "E6" | "E7",
  frozen_manifest_sha256: lowercase_hex_SHA256,
  phase7: {
    run_id: UUID, query_id: UUID | null, snapshot_revision: UUID,
    plan_id: UUID, decision: "ANSWER" | "ABSTAIN",
    source_verification_status: "enabled" | "disabled_ablation" | "unavailable",
    handoff_schema_version: string, handoff_sha256: lowercase_hex_SHA256
  },
  post_controller_phase6_verification: {
    event_id: UUID, verification_run_ids: [UUID], status: "completed" | "partial" | "failed",
    verifier_name: string, verifier_version: string,
    configuration_digest: lowercase_hex_SHA256,
    started_at: RFC3339_datetime, completed_at: RFC3339_datetime,
    results: [EvidenceVerificationLinkV1]
  } | null,
  canonical_source_validation: {
    status: "passed" | "failed" | "not_run",
    results: [CanonicalSourceLinkV1]
  },
  claim_level_citation_verification: {
    status: "passed" | "failed" | "not_run",
    claims: [ClaimCitationLinkV1],
    citation_coverage: number_0_to_1,
    configuration_digest: lowercase_hex_SHA256 | null
  },
  experiment_eligibility: {
    status: "eligible" | "ineligible",
    reason_codes: [string]
  },
  answer_release_eligibility: {
    status: "eligible" | "ineligible" | "abstained",
    reason_codes: [string]
  },
  answer_response: AnswerResponse | null,
  failure_code: FailureCodeV1 | null,
  created_at: RFC3339_datetime
}

EvidenceIdentityV1 {
  snapshot_revision: UUID, document_id: UUID, chunk_id: UUID,
  source_span_id: UUID, evidence_id: UUID, assertion_id: UUID,
  plan_id: UUID, relation_key: string,
  start_char: nonnegative_integer, end_char: positive_integer,
  original_start_offset: nonnegative_integer, original_end_offset: positive_integer
}

EvidenceVerificationLinkV1 {
  identity: EvidenceIdentityV1, verification_id: UUID,
  classification: "SUPPORTED" | "CONTRADICTED" | "INSUFFICIENT" |
                 "UNCERTAIN" | "SOURCE_UNAVAILABLE" | "MIXED",
  source_status: "active" | "withdrawn" | "unavailable",
  exact_source_text_sha256: lowercase_hex_SHA256
}

CanonicalSourceLinkV1 {
  identity: EvidenceIdentityV1,
  status: "passed" | "failed",
  source_status: "active" | "withdrawn" | "unavailable",
  exact_source_text_sha256: lowercase_hex_SHA256 | null
}

ClaimCitationLinkV1 {
  claim_id: UUID, claim_key: string,
  claim_verification_id: UUID,
  claim_status: "SUPPORTED" | "PARTIALLY_SUPPORTED" | "UNSUPPORTED" |
                "CONTRADICTED" | "UNCERTAIN" | "INVALID_CITATION",
  citations: [{citation_id: UUID, evidence_id: UUID,
               citation_verification_result_id: UUID,
               status: "VERIFIED" | "INVALID" |
                 "IRRELEVANT" | "UNSUPPORTED" | "CONTRADICTED" | "UNCERTAIN"}],
  critical: boolean
}

FailureCodeV1 = "UNAUTHORIZED_EXPERIMENT" | "INVALID_MANIFEST" |
  "INVALID_PHASE7_HANDOFF" | "PAIR_INELIGIBLE" | "POST_VERIFICATION_MISSING" |
  "POST_VERIFICATION_INCOMPLETE" | "EVIDENCE_IDENTITY_MISMATCH" |
  "EVIDENCE_INSUFFICIENT" | "SOURCE_MISSING" | "SOURCE_WITHDRAWN" |
  "SOURCE_TUPLE_MISMATCH" | "SOURCE_TEXT_MISMATCH" | "SOURCE_HASH_MISMATCH" |
  "PHASE8_HANDOFF_REJECTED" | "CLAIM_CITATION_FAILED" | "PHASE8_GATE_FAILED" |
  "PROCESSING_FAILED"
```

`lowercase_hex_SHA256` is exactly 64 lowercase hexadecimal characters; timestamps are timezone-aware
RFC 3339 values; integer intervals use Unicode code-point offsets and must satisfy the existing
non-empty half-open interval rules. `frozen_manifest_sha256` covers the exact frozen manifest bytes.
`handoff_sha256` and `event_digest` must use one frozen canonical-JSON digest profile named in the
manifest; that profile must be selected and tested before preregistration.

The manifest referenced by this request must itself identify the explicitly authorized experiment,
approved arm/cohort/configuration scope, contract version, owner-approval record reference, approval
time, and frozen digest. No current authorization registry or manifest signature contract was
verified; these are future prerequisites, not existing capabilities.

`AnswerResponse` refers to the existing Phase 8 response contract in
`apps/api/app/schemas/answers.py`; it is nullable because a rejected or abstained attempt has no
released answer. For Mode A, the existing `QualifiedAnswerEvidence.phase7_verification` field must
not be populated from post-controller results; those results remain in the separate envelope and
are linked by verification ID. `EvidenceIdentityV1` must match the original Phase 7 reference, the
post-controller `EvidenceVerificationResult` (`run_id`, `assertion_id`, evidence/source IDs, both
intervals, and snapshot), and the canonical resolver's source tuple exactly. The SHA-256 is over
UTF-8 bytes of the exact source text returned by canonical resolution; it supplements and never
replaces the canonical source check. A reference without graph `evidence_id` or `assertion_id` cannot
be linked to a relation-level Phase 6 result under these requirements and therefore fails closed for
this contract; no generic-source exception is introduced. A Phase 6 result set must cover every
graph evidence identity required by the handoff and Phase 8 plan exactly once; extra, duplicate,
missing, or cross-pair results are invalid. The existing Phase 6 `EvidenceVerificationResult`
supplies the per-evidence record, but no current aggregate experiment event contract was found. The
proposed immutable event envelope is:

```text
PostControllerVerificationEventV1 {
  event_id: UUID, experiment_id: UUID, pair_id: UUID, arm: "E6" | "E7",
  phase7_run_id: UUID, verification_run_ids: [UUID],
  status: "completed" | "partial" | "failed",
  verifier: VerificationMethodMetadata,
  result_ids: [UUID], started_at: RFC3339_datetime, completed_at: RFC3339_datetime,
  event_digest: lowercase_hex_SHA256
}
```

It is append-only after completion. Each `result_id` must resolve to an existing
`EvidenceVerificationResult` whose `run_id` is included in `verification_run_ids`; every listed run
must resolve to a completed Phase 6 `verification_runs` row and associated run events. The current
`verification_runs` table represents one assertion per run and stores snapshot, status, verifier,
configuration digest, and timestamps; `verification_run_events` stores lifecycle event IDs. These
generic records do not bind the run set to an E6/E7 arm, experiment/pair, or Phase 7 run, and no
append-only enforcement was verified. The proposed envelope supplies that missing experiment
binding; future implementation must establish immutable event semantics or provide equivalent
independent inventory protection.

`experiment_eligibility` is pair/data validity under the preregistered match rules, not answer
quality. A valid Phase 7 abstention or a valid Phase 8 non-release remains an observed experiment
outcome and does not by itself make the pair ineligible. Identity, manifest, snapshot, plan, budget,
candidate-stream, assertion, evidence-reference, or frozen-settings mismatch makes it ineligible;
the attempt and reason remain in the artifact. `answer_release_eligibility` is a separate decision:
it is `eligible` only if every required gate below passes. It authorizes no release on its own; only
the fully validated Phase 8 response may carry `ANSWER_RELEASED` and answer text.

### Validation order and failure states

1. **Experiment authorization:** verify an explicitly authorized, frozen experiment manifest,
   manifest digest, adapter-contract version, arm, pair membership, and idempotency. Otherwise record
   `UNAUTHORIZED_EXPERIMENT` or `INVALID_MANIFEST`; no Phase 8 processing.
2. **Persisted Phase 7 validation:** load and validate the stored execution request, external plan,
   run response, handoff schema, query/snapshot/plan identities, complete-witness, assertion bindings,
   evidence/citation references, and original mode/status. Any missing or inconsistent item is
   `INVALID_PHASE7_HANDOFF`. A Phase 7 abstention remains a valid observed arm outcome, is not sent
   to generation, and has answer-release eligibility `abstained`; retain pair-level checks and the
   outcome in the experiment record.
3. **Pair eligibility:** compare the frozen E6/E7 pair's candidate-stream flag, snapshot, plan and
   version, budgets, assertion IDs, evidence references, and generation/verifier settings. Mismatch
   is `PAIR_INELIGIBLE` (preserved, not silently removed).
4. **Post-controller verification event:** for a Phase 7 `ANSWER`, require a completed, distinct
   event timestamped after the relevant controller run, on the exact expected evidence set, with the
   preregistered verifier and configuration. Missing/partial/failed event is `POST_VERIFICATION_MISSING` or
   `POST_VERIFICATION_INCOMPLETE`; identity or digest mismatch is `EVIDENCE_IDENTITY_MISMATCH`.
   `CONTRADICTED`, `UNCERTAIN`, `MIXED`, `INSUFFICIENT`, and `SOURCE_UNAVAILABLE` remain their actual
   statuses; they cannot be upgraded. Such evidence is never qualifying or cited evidence. If it is
   required by a claim/plan, answer eligibility is false; otherwise it must be explicitly excluded
   from generation/citation inputs. A Phase 7 `ABSTAIN` is a valid observed arm outcome with no
   verification event and no generation, not a released answer.
5. **Canonical-source validation:** independently resolve each exact reference against the frozen
   canonical snapshot; compare source IDs, offsets, exact text, and digest. Failures include
   `SOURCE_MISSING`, `SOURCE_WITHDRAWN`, `SOURCE_TUPLE_MISMATCH`, `SOURCE_TEXT_MISMATCH`, and
   `SOURCE_HASH_MISMATCH`.
6. **Phase 8 input/handoff checks:** enforce complete-witness/plan consistency and source eligibility
   using the post-controller results without modifying the Phase 7 record. Failure is
   `PHASE8_HANDOFF_REJECTED` or `EVIDENCE_INSUFFICIENT`.
7. **Generation and claim/citation verification:** run the same frozen Phase 8 generator and
   verifier configurations for both arms. Any invalid/missing citation, unsupported/contradicted
   critical claim, failed citation threshold, or verifier/provider failure blocks release with
   `CLAIM_CITATION_FAILED`, `PHASE8_GATE_FAILED`, or `PROCESSING_FAILED`.
8. **Final release decision:** construct and validate the existing `AnswerResponse`. Release is
   eligible only if the existing Phase 8 grounding, citation coverage, verified-citation, critical
   claim, abstention, and response-schema checks pass. Otherwise persist a non-release outcome with
   reason and no answer text.

Every failure is terminal for that attempt unless a retry is explicitly allowed by the frozen
idempotency/retry policy; a retry uses the same inputs/configuration and cannot relax a gate. Failure
events and all raw attempted inputs/outputs remain auditable.

### Validator compatibility and requirement for a new contract

**Finding: a new experiment-only validation contract is necessary** if the design is to use separate
post-controller result events without changing the existing `AnswerHandoffValidator.validate()`.
The existing validator requires the Phase 7 handoff itself to report verification `enabled` and
looks up result IDs attached to that handoff. It cannot truthfully accept Mode A's original
`disabled_ablation` status plus a later distinct event. Do not construct a derived handoff that
changes that status, point its IDs to later events, toggle settings, or call the normal endpoint as a
workaround.

The proposed new contract must validate the original persisted Phase 7 request, plan, response and
handoff, then load the separately persisted post-controller event; enforce exact identity/provenance
bindings; perform the same canonical source checks; and apply the unchanged Phase 8 generation,
claim/citation, abstention and answer-release rules. The ordinary validator and endpoint remain
unchanged and continue to reject Mode A. Both E6 and E7 must use the same experiment-only contract
for the common downstream stage to avoid asymmetric processing. This is a design requirement only;
equivalence to all Phase 8 gates is not demonstrated until independent review and tests pass. Until
then the adapter must fail closed and must not emit `ANSWER_RELEASED`.

### Read-only Phase 8 gate-equivalence traceability review — 2026-12-03

This mapping is based on the inspected implementation, not test results. “Proposed enforcement” is
design only; no row is demonstrated or passed by this review.

**Inspected enforcement symbols:** `apps/api/app/services/answer_pipeline.py` —
`AnswerSourceResolver.resolve` (68), `AnswerHandoffValidator.validate` (174),
`_validate_plan_bindings` (373), `_plan_claims` (425), `lexical_verify_claim` (490);
`apps/api/app/services/answer_execution.py` — `generate` (65), `verify` (171), `_assess` (289);
`apps/api/app/api/answers.py` — `/generate` (46), `/verify` (58);
`apps/api/app/schemas/agra.py` — `AGRAQueryPlan` (158), `AGRAAnswerReadyHandoff` (513),
`AGRARunResponse` (549); `apps/api/app/schemas/answers.py` — `StoredAnswerHandoff` (274),
`AnswerResponse.validate_release` (330); `apps/api/app/schemas/verification.py` —
`EvidenceVerificationResult` (145); `apps/api/app/db/agra_store.py` — `save` (28),
`_handoff_envelope` (57); `apps/api/app/db/verification_store.py` — `start_run` (150),
`finish_run` (243); `apps/api/app/db/answer_store.py` — `save` (39),
`record_reverification` (198); `apps/api/app/models/documents.py` — verification run/event/results
tables (269–310), generated answer/audit tables (452–563); and
`apps/api/app/core/answer_config.py` — release-relevant settings (31–33).

| Phase 8 requirement | Existing enforcement location | Proposed experiment-only enforcement | Evidence required | Negative test | Independent verification criterion |
|---|---|---|---|---|---|
| Explicit experiment authorization and correct arm | No experiment registry or E6/E7 arm check in `apps/api/app/api/answers.py::generate_answer` (route accepts a Phase 7 run ID); no experiment fields in `AGRAExecutionRequest` / `AGRARunResponse`. | Validate a frozen, owner-authorized manifest before any processing; verify experiment ID, pair ID, arm, exact Phase 7 run allowlist, contract version, and manifest digest. Caller-supplied `arm` alone is never authority. | Signed/otherwise independently authenticated approval reference; frozen manifest and arm-to-run mapping; digests; authorization record. These do not currently exist as a verified control. | Unknown experiment, altered manifest, wrong arm, or run not listed in that arm is rejected and retained as `UNAUTHORIZED_EXPERIMENT` / `PAIR_INELIGIBLE`. | An independent reviewer submits unauthorized and cross-arm requests and verifies rejection before Phase 6/Phase 8 work; confirms no production route or config was used. |
| Phase 7 run, request, query, snapshot and handoff identity | `AnswerHandoffValidator.validate()` in `answer_pipeline.py` checks stored schema version, run/query/snapshot/query-text/mode/decision identity; `AGRAStore._handoff_envelope()` persists request/handoff; `StoredAnswerHandoff` schema. | Reload persisted `AGRAExecutionRequest`, `AGRARunResponse`, handoff, query plan and summary; compare every ID and digest to manifest; never trust submitted payload copies. | Original persisted rows and model-valid documents; run ID, query ID, exact query, snapshot, mode, schema version, handoff hash. | Cross-run query ID, snapshot, query text, mode, handoff version, or digest mismatch is rejected. | Independent comparison of all stored fields to source records and a test that mutates each identity dimension separately. |
| Phase 7 decision, Mode A status, complete witness and abstention | `AGRARunResponse.decision_contract` and `AGRAAnswerReadyHandoff` in `schemas/agra.py`; `AnswerHandoffValidator.validate()` checks `ANSWER`, answer-ready stage, complete witness, sufficient plan and contradictions. `AnswerExecutionService.generate()` returns `ABSTAINED` without generation when Phase 7 abstains. | Preserve exact `phase7.source_verification_status`; validate complete-witness and every plan obligation. A valid Phase 7 abstention remains an observed non-release and skips generation. Mode A must remain `disabled_ablation`. | Original Phase 7 response and handoff, plan, witness, sufficiency, contradiction/uncertainty assessments, timestamps. | Rewrite Mode A as enabled; incomplete/missing witness; unresolved material contradiction; call generation after Phase 7 abstention. | Independent test asserts original persisted status unchanged and no generation call/output on abstention or invalid witness. |
| Externally validated plan and graph assertion binding | `AGRAQueryPlan` Pydantic validation in `schemas/agra.py`; `AnswerHandoffValidator._validate_plan_bindings()` checks each planned relation’s assertion, snapshot, predicate, subject/object aliases and qualifiers; `_plan_claims()` requires every relation obligation. | Repeat these checks against the exact persisted plan/witness; bind plan ID/version and all relation/assertion IDs to the manifest and evidence event. | Validated plan, validator/version, complete witness, relation keys, assertion rows and snapshot. | Missing relation, undeclared entity, assertion from another snapshot, predicate/endpoint/qualifier mismatch. | Independently enumerate all plan relations and prove one-to-one completion/assertion coverage in both arms. |
| Phase 7 source-verification gate and separate post-controller Phase 6 event | `AnswerSettings.allow_ablation_handoff=False` by default; `AnswerHandoffValidator.validate()` rejects ablation mode unless enabled, then still unconditionally requires `source_verification_status == "enabled"`; by default it looks up Phase 6 result IDs stored on the Phase 7 handoff. | Proposed contract validates a distinct, completed post-controller event for each `ANSWER` arm, groups all per-assertion verification runs, verifies event-to-experiment/pair/arm/Phase 7 run binding, and preserves actual classifications. The production validator remains unchanged. **This is not identical current-validator behavior and does not establish gate equivalence. The owner has approved no current release exception; any later exception requires a separate decision after independent evidence review.** | Completed `verification_runs`, lifecycle events, all result IDs, verifier/config digests, post-controller timestamps, and immutable wrapper linking each run to the original arm/run. Current tables lack that experiment binding. | Missing/partial/failed event; event predates or points to another Phase 7 run; a result ID is missing, duplicate, wrong assertion/arm, or not completed. Also verify ordinary endpoint continues rejecting Mode A. | Independent event reconstruction from run rows/results; exact required-result coverage; verify no status or original handoff rewrite occurred; prove no release eligibility until all separate gates pass. |
| Evidence-reference integrity and scope coverage; graph-bound versus generic spans | `AnswerHandoffValidator.validate()` rejects empty refs, duplicate canonical span keys, and qualifying/citation set mismatch. `AGRAEvidenceReference` permits optional `evidence_id`/`assertion_id`; `AnswerSourceResolver.resolve()` has graph and generic span paths. `_validate_plan_bindings()` requires graph assertions for relation claims; `_plan_claims()` only selects evidence whose `assertion_id` matches a planned assertion. | Require exact agreement of qualifying and citation reference sets using the full evidence identity, not only span coordinates. Preflight the entire set against all plan obligations. For every source used to support a relation claim, require graph evidence/assertion binding plus post-controller Phase 6 result. Generic spans cannot silently count as relation evidence; exclude or reject them under a frozen rule. | A complete inventory of qualifying refs, citation refs, plan obligations, assertion IDs, graph evidence IDs, and generic refs, per question and arm. **Dataset-level coverage is not demonstrated.** | Null/missing graph IDs, generic ref presented as relation support, duplicate/missing/extra ref, qualifying/citation set mismatch, planned relation without graph assertion/evidence, or unbound evidence ID cannot pass. | Independent 100% reconciliation: every plan obligation and evidence item offered to claim generation is classified; qualifying/citation reference sets are equal by full identity; no unbound/generic item is counted as Phase 6-verified relation support. |
| Canonical-source identity, exact span and lifecycle | `AnswerSourceResolver.resolve()` and `CanonicalSourceResolver.resolve()` validate published snapshot, graph evidence tuple/alias, chunk text hash/code-point length, normalized-to-original offsets, exact text and active/withdrawn status. `AnswerHandoffValidator` requires the answer snapshot and compares Phase 6 tuples to canonical resolution. | Re-run the same canonical resolver independently for every evidence input and eventual citation; compare full identity (snapshot, document, chunk, span, evidence, assertion, both intervals), exact text, source status and source digest. Do not use a new weaker resolver. | Canonical snapshot and source rows; stored text/chunk hashes; exact intervals and text; result/source status. | Missing/withdrawn source, changed hash/text/offset, alias mismatch, cross-snapshot or swapped evidence/assertion. | Differential fixture: proposed validator and production resolver return identical pass/fail and exact resolved text for graph and generic spans; negative corpus for each tuple component. |
| Phase 6 classification, insufficiency, contradiction and uncertainty | `AnswerHandoffValidator.validate()` maps non-`SUPPORTED` Phase 6 classifications to `INSUFFICIENT`, `CONTRADICTORY`, or `UNCERTAIN`; `_plan_claims()` enforces evidence counts/source groups; `_assess()` blocks conflicts/uncertainty and unsupported claims. | Preserve each actual Phase 6 classification, apply identical qualification, contradiction, uncertainty and evidence-count/source-group rules; no upgrading or silent dropping of required evidence. | Actual `EvidenceVerificationResult` classifications and relation/plan evidence requirements, including excluded items and reasons. | `INSUFFICIENT`, `UNCERTAIN`, `MIXED`, `CONTRADICTED`, unavailable, missing required source group/count; each must not be treated as supported. | Compare classification-to-eligibility and final claim outcomes against the existing code’s decision table for all enum values. |
| Evidence count/size budgets and source groups | `AnswerHandoffValidator.validate()` checks max evidence and source-character bounds; `_plan_claims()` checks passage counts, distinct groups and required groups. `AnswerSettings` contains those limits. | Apply the same or stricter values and bind their effective configuration digest; do not lower bounds/requirements or silently truncate evidence. | Frozen effective settings and actual evidence/group counts/character lengths. | Over-limit evidence, missing source group, under-count, truncation, or config digest mismatch blocks processing/release. | Independently recompute limits from persisted evidence and confirm adapter settings are no weaker than the approved Phase 8 configuration. |
| Generation settings and generated claim set | `AnswerExecutionService.generate()` calls `execute_generation()`; `AnswerSettings.configuration_digest` covers provider/model/prompt/temperature/token/retry settings; `_assess()` requires exact planned claim keys with no duplicates/omissions/extras. | Experiment runner uses identical frozen generation settings for paired arms and the same claim planner/generator semantics; output claim keys/evidence IDs must remain within the validated plan. | Provider/model and prompt/config digests; request/response metadata; planned and generated claim sets; usage/latency. | Config differs by arm or from authorized frozen config; missing/duplicate/extra claim key; evidence ID outside claim’s allowed assertions. | Independent replay of synthetic provider fixtures and set comparison; verify production configuration was not modified. |
| Claim-level citation verification | `lexical_verify_claim()` checks evidence eligibility/assertion, relation cue/endpoints in source and generated text; `_assess()` binds generated claim to citations/evidence and stores `ClaimVerificationResult`. `/verify` re-resolves citations and rechecks them. | Use the same verifier/version and citation/evidence bindings; retain downstream Phase 6 result separately from `phase7_verification` and do not represent post-controller output as Phase 7. | Claim ID/key, citation/evidence IDs, exact quote/source tuple, verifier version/configuration, result and explanation. | Citation belongs to wrong claim, invalid/irrelevant quote, absent source evidence, unsupported relation wording, or wrong verifier digest. | Compare claim/citation records to exact generated claim and source; independently rerun the configured verifier and reconcile result IDs. |
| Grounding, citation coverage and configured threshold | `AnswerExecutionService._assess()` requires all planned claims supported; citation coverage must meet `citation_coverage_threshold` and contain at least one verified citation; `AnswerSettings` defaults threshold to 1.0 but permits lower values. | Enforce the frozen approved Phase 8 threshold and all planned critical claims. No experimental override may lower threshold or change the acceptance rule. | Frozen production/experiment settings digest and full claim/citation statuses/denominators. | Any unsupported critical claim, failed citation, zero verified citations, below-threshold coverage, or altered threshold prevents release. | Independently recalculate every count/denominator and verify threshold/config digest against the approved manifest. |
| Final answer-release response constraints | `_assess()` releases only when grounding and citation checks pass; `AnswerResponse.validate_release()` in `schemas/answers.py` requires answer text, passing grounding/citations, claims/citations, and verified citations for every critical claim. | Construct and validate the existing `AnswerResponse`; `ANSWER_RELEASED` and answer text are permitted only if all checks pass. Any failure stores a non-release outcome with no answer text. | Full response, all claims/citations/verification records, grounding/citation assessments, outcome and reason. | Force answer text on non-release; remove a critical claim citation; mark citation unverified; bypass response model validation. | Independently call existing response schema validation on positive/negative fixtures and verify no released text exists in any failure record. |
| Abstention and processing failures | `AnswerExecutionService.generate()` handles Phase 7 abstention, invalid handoff, canonical source error, generation unavailable/error; `_assess()` emits `VERIFICATION_FAILED` or `ABSTAINED` if gates fail. | Preserve status and failure reasons; never retry with altered/relaxed gates; retain the attempt for analysis. | Phase 7 decision, exception/failure code, no-generation trace when abstaining, non-release response. | Phase 7 abstention or failed/missing evidence produces generation/release; retry changes settings or source IDs. | Independent trace inspection verifies branch and no `ANSWER_RELEASED` on each injected failure. |
| Production isolation and normal endpoint/configuration | `/api/answers/generate` takes only `agra_run_id`; `AnswerSettings` defaults ablation handoff off and verified Phase 7 handoff required. No experiment-specific auth is present in the route. | Separate non-public CLI/service with allowlisted manifest and explicit authorization; no changes to route, service default config, or production validator. | Route/config snapshots before/after; access-control evidence; authorization logs. | Attempt to use adapter through normal endpoint, without authorization, or after changing endpoint/config flags. | Independent deployment/config diff and route inventory proves experiment-only path is unreachable through normal answer API and defaults are unchanged. |
| Persisted run/event integrity, append-only behavior and tamper detection | `verification_runs` has one assertion per run; `verification_run_events` stores accepted/running/final events; `verification_results` stores results. `finish_run()` updates run status and inserts events. `AGRAStore` and `AnswerStore` persist records; `record_reverification()` appends. Inspected models/stores do not enforce immutable rows or cryptographic event chains. | Add an experiment-level signed/anchored envelope binding manifest, arm, Phase 7 run, all Phase 6 run/result IDs, canonical checks, response and outcome. Use append-only storage plus an independently controlled anchor; hash alone is not tamper evidence. | Event/run/result rows, canonical serialized bytes, signatures or trusted external digest checkpoint, ACL/audit evidence, verified backup/inventory. None is currently verified for this experiment. | Alter/delete a result, event, response, or mapping after freeze; replay an ID under another arm; change payload while recomputing an unkeyed digest. Each must be detected or access denied. | Independent verifier validates signature/anchor from a separate trust boundary, compares complete inventory, and tests tampering against a disposable fixture. |
| Canonical JSON profile and digest semantics | No canonical profile is approved for production AGRA handoffs, Phase 6 events, or answer responses. The isolated synthetic harness now has its own non-normative `e6e7-synthetic-event-chain-v1`; it does not alter or establish a production profile. `request_digest` and chunk SHA-256 do not bind the complete experiment event. | Before any real-run preregistration, separately approve a production serialization/profile and covered fields, then sign or checkpoint the digest outside the ordinary mutable store. The synthetic Python JSON profile is not transferable as an approved production choice. | Production profile/version; test vectors for Unicode, numbers, key order, nulls; signed/checkpointed digest and key-custody evidence. | Reorder keys/change Unicode representation/alter a result; canonical digest should be stable for semantically identical canonical JSON and differ for any covered semantic change; replace both payload and untrusted digest. | Independent implementation reproduces production digest test vectors and validates the external signature/checkpoint; key holder is separate from writer. |
| Idempotency, retries and complete audit | `AnswerExecutionService.generate()` derives an idempotency key from run/config/token; `AnswerStore.save()` enforces unique key; verification store checks idempotency request digest; run and answer trace events are persisted. | Reuse exact-input idempotency, include experiment/pair/arm/manifest/event IDs in key material, preserve every retry/failure, and forbid gate-relaxing fallback. | Request/config digests, idempotency conflict events, attempt histories and ordered trace. | Reuse key with altered request, duplicate event IDs, retry with changed config, or omit failed attempt. | Independent retry/recovery test proves same input returns same record and altered input conflicts without overwriting history. |

#### Scope-coverage finding

The implementation demonstrates that Phase 8 relation claims are built from graph assertions and
that `_plan_claims()` selects only eligible evidence carrying an assertion ID in the plan. This is
not evidence that every MuSiQue paragraph or every Phase 7 evidence reference is graph-bound. The
Phase 7 reference schema explicitly allows `evidence_id` and `assertion_id` to be null, while Phase 8
also has a generic canonical-span path. Under the production default, however, every qualifying
reference must have a persisted Phase 6 result; generic references have no assertion/evidence pair
to resolve in that result map and cannot satisfy the default gate. The adapter must not infer
coverage from schema constraints. Before the experiment, produce a read-only per-question inventory
showing every plan obligation, qualifying/citation reference, graph evidence/assertion binding,
post-controller result, and any generic/unbound reference. Any unsupported required obligation or
unbound evidence offered for a claim makes that arm non-release eligible; population-level scope
coverage remains **unverified** until that inventory exists.

#### Integrity and gate-equivalence findings

1. **No experiment identity binding exists in the current Phase 7/6/8 data model.** A proposed
   manifest and event wrapper must bind `experiment_id`, `pair_id`, `arm`, `phase7_run_id`, query,
   snapshot, plan, candidate stream, budgets, assertions, and exact evidence set. No owner-authorized
   experiment registry, signature, or access-control enforcement is implemented.
2. **Verification event coverage is per assertion, not a completed experiment event.** Current run
   rows/events can provide result material, but the proposed aggregate must list all per-assertion
   verification run IDs and prove exact, duplicate-free evidence coverage. Its arm/run binding is
   not present today.
3. **Append-only and tamper detection are not demonstrated.** Inserts and lifecycle event rows are
   visible, but the inspected schemas/stores provide no update/delete prohibition, signed chain, or
   independent protected digest. A hash stored with the same mutable record cannot prove integrity.
4. **The production canonical JSON profile remains unresolved.** Existing chunk `text_sha256` and
   Phase 6 `request_digest` do not hash the complete experiment event. The new test-only Python JSON
   chain profile does not settle the production profile; RFC 8785/JCS + UTF-8 + SHA-256 remains only
   one possible production proposal. Tamper detection additionally needs a signature or digest
   checkpoint in an independent trust boundary. The archive destination is deferred and no key
   custodian is appointed, so this protection is not currently available.
5. **AnswerResponse provenance has a field-semantics gap.** The current evidence qualification has
   `phase7_verification`; the Phase 8 `_assess()` copies this into
   `ClaimVerificationResult.proposition_assessment`. A post-controller Phase 6 result must not be
   written into the Phase 7 field. If the proposed adapter reuses `_assess()` unchanged for Mode A,
   proposition assessment may be emitted as `INSUFFICIENT` despite a downstream Phase 6 pass. A
   separately reviewed experiment result wrapper or adapter-specific assessment mapping is needed;
   it must retain the downstream result ID/classification without mislabeling it and must still pass
   the existing `AnswerResponse` release schema.
6. **The existing production threshold is configurable.** `AnswerSettings.citation_coverage_threshold`
   defaults to 1.0 but accepts any value from 0 through 1. Equivalence requires a frozen, owner-
   approved effective configuration and proof the experiment did not lower the threshold or relax
   another bound. A version label alone is not enough; compare the effective configuration digest.
7. **Mode A rejection is itself an active answer-release restriction.** The normal settings and
   validator explicitly reject ablation handoffs. A distinct experiment-only contract would create a
   special route that can accept Mode A after later verification; that is not behaviorally identical
   to the production validator. The existing owner decision authorizes design of a contract, but the
   exact policy interpretation is captured by the owner-approved policy below: no general Mode A
   release exception; Mode A remains non-releasable. Isolated synthetic implementation and tests are
   authorized, but no release exception is approved and no gate equivalence is yet demonstrated.

#### Smallest recommended design

Use one isolated, non-routed experiment runner and one new, strict experiment validation contract
shared by E6 and E7. It should read but never rewrite Phase 7 rows; verify an authorized frozen
manifest; load actual post-controller Phase 6 run/result rows; verify every pair/arm/run/evidence
binding; rerun the existing canonical source resolver; and produce the same Phase 8 `ValidatedAnswerInput`
semantics before invoking the same generation, lexical claim/citation verification, abstention, and
`AnswerResponse` release rules. Keep downstream Phase 6 fields in a separate sidecar and never place
them in `phase7_verification`. The contract should fail closed on generic/unbound evidence unless
the owner separately approves and validates an applicable Phase 6 route for it. Preserve the exact
production effective settings and threshold digest. Do not call the public answer endpoint or alter
`AnswerHandoffValidator.validate()`.

This is the smallest **proposed** architecture, not a proven implementation. It still requires a
manifest authorization mechanism, complete graph-evidence scope inventory, a trusted append-only or
externally anchored event record, frozen digest profile/key custody, and a reviewed way to keep
`AnswerResponse` proposition-assessment fields accurate. Until those controls and a one-to-one
gate/test trace are implemented and independently tested, gate equivalence is **NOT DEMONSTRATED**
and no answer release is permitted.

### Output contract and prohibited operations

For every attempt, the proposed immutable experiment record contains the experiment/pair IDs; arm;
original Phase 7 run, request, plan, query, and snapshot IDs; `phase7_source_verification_status`;
matched-stream and budget/query-plan checks; exact evidence-reference IDs;
`post_controller_phase6_verification`; `canonical_source_validation`;
`claim_level_citation_verification`; `final_answer_release_eligibility`; configuration digests and
timestamps; and explicit inclusion/exclusion or failure reasons. Raw claims, citations, verifier
details, provider metadata, latency/usage, and final outcomes are preserved according to the frozen
experiment protocol.

The adapter is prohibited from mutating Phase 7 runs, query plans, source records, graph assertions,
snapshots, or historical results; synthesizing Phase 6 results or `SUPPORTED` classifications;
rewriting Mode A as Mode B; suppressing contradictions or abstentions; changing Phase 8 settings;
calling the normal public endpoint with altered policy; silently retrying with relaxed gates; or
releasing an answer when any existing Phase 8 acceptance condition fails. Failure yields a recorded
non-release outcome (`ABSTAINED`, `INVALID_HANDOFF`, or equivalent experiment failure), never a
best-effort answer.

### Evaluation proposal (not yet preregistered)

- **Primary proposed estimand:** intention-to-treat paired difference E7 minus E6 in the rate of
  correct answers with complete, Phase 8-verified citations across all preregistered eligible matched
  questions. An arm that abstains, fails validation, or does not release counts as no joint success;
  it is not dropped from the denominator. Dual-release-only comparisons may be secondary descriptive
  analyses and must be labeled as conditional. The eligible-pair definition and endpoint scoring
  rubric still require owner approval before preregistration.
- **Phase 7 outcomes:** answer-ready/abstention rate; complete-witness and relation-obligation
  coverage; retrieval/action/graph-expansion counts; evidence sufficiency and contradiction/uncertainty
  counts; and compute/latency cost. Keep Phase 7 verification state separate from later verification.
- **Phase 8 outcomes:** answer exact match and token F1 where a valid reference exists; claim-level
  support and citation precision/recall; joint correct-answer plus complete-citation rate; release,
  abstention, invalid-handoff and verification-failure rates; latency, tokens, and provider cost.
  Use the definitions in `phase_9_experiment_design.md`, Phase 8 grounding/citation documents, and
  the frozen experiment protocol; do not invent outcomes for missing references.
- **Baseline:** E7/Mode B paired replay on the identical stored candidate stream, canonical snapshot,
  query plan/version, graph assertion IDs, evidence references, budgets, and generation/verifier
  settings. Other registered baselines may be reported separately, not substituted for the paired
  E7 control.
- **Failure/exclusion handling:** retain every attempted pair and both raw arm records. A pair is
  ineligible if candidate-stream match is false or snapshot, plan/version, budgets, assertion IDs,
  evidence references, or generation settings differ. Also fail closed on missing/invalid plans,
  canonical-source mismatch, absent required downstream Phase 6 results, unresolved critical
  contradictions, malformed handoff, provider/verifier failure, or identity mismatch. Record each
  reason; do not silently delete exclusions or count a failed release as a verified answer.

The smoke cohort remains descriptive only under the approved Phase 9 methodology; this design
introduces no semantic pass/fail threshold or statistical claim.

### Preregistration, verification, and future acceptance tests

Before any implementation or run: freeze the exact estimand/endpoints and denominators, pair and
exclusion rules, post-controller Phase 6 policy, Phase 8 integration interpretation, generation and
verifier versions/settings, raw artifact contract, and analysis code/version. Obtain the required
owner approvals and independent design review. Do not use hidden MuSiQue answers/support labels to
construct plans, assertions, or evidence.

Any later implementation would require separately authorized synthetic tests for **both E6 and E7**,
including:

1. **E6 positive:** a valid complete-witness Phase 7 answer remains `disabled_ablation`; a distinct,
   later, complete post-controller event with exact `SUPPORTED` results and canonical active source
   bindings is accepted by the experimental contract. Answer text is still withheld unless all
   Phase 8 generation, claim/citation, and release checks pass.
2. **E7 positive:** original Phase 7 status remains `enabled`; a separate post-controller event is
   required and recorded, not substituted with the earlier Phase 7 results. Same downstream
   configuration and Phase 8 checks are applied as E6.
3. **Abstention:** Phase 7 `ABSTAIN` with null post-controller event remains an eligible observed
   arm outcome when pair rules pass; no generation or answer release occurs.
4. For both arms, the original status remains unchanged and the separate event never mutates the
   Phase 7 run. Missing event for an `ANSWER`, event before controller completion, partial/failed
   event, duplicate/extra/missing result, or wrong verifier configuration fails closed.
5. Strict arm/run/query/snapshot/plan/budget/assertion/evidence identity matching; every mismatch
   fails closed and is retained in the attempt record. A generic citation reference lacking graph
   evidence/assertion linkage cannot acquire a fabricated Phase 6 result.
6. Canonical-source validation detects absent, withdrawn, hash/offset/text-mismatched, and
   cross-snapshot sources. Each failure blocks release.
7. `CONTRADICTED`, `UNCERTAIN`, `MIXED`, `INSUFFICIENT`, or `SOURCE_UNAVAILABLE` results retain those
   classifications; required affected claims cannot release. Excluded evidence is never presented
   as support.
8. Claim/citation tests cover missing/invalid/irrelevant/unsupported/contradicted/uncertain citations,
   incomplete coverage, unsupported critical claims, abstention, provider/verifier failure, and
   Phase 8 response-schema restrictions. Any required failure prevents release and answer text.
9. Unauthorized/unfrozen experiment, digest mismatch, wrong arm, replayed idempotency key with
   altered input, and normal-endpoint access attempts are rejected. The normal validator/endpoint
   and production configuration remain unchanged and continue rejecting Mode A.
10. Independent conformance review compares every existing Phase 8 validation/release requirement
    against the proposed contract and a named synthetic test; paired determinism, audit/raw artifact
    completeness, idempotent retry, and interruption recovery are also checked.

### Independent review and sign-off criteria

The owner has authorized independent reviewer appointment and review, but no reviewer is identified
or appointed. Once appointed under the existing candidate-information safeguards, an independent
reviewer who did not author the adapter implementation must receive the frozen design, exact schema
version, requirement-to-test trace matrix, synthetic fixture definitions, complete test outputs, and
configuration/source digests. The reviewer must verify that every Phase 8 gate has an equal or
stricter check, no check depends on a rewritten Phase 7 status, all negative tests fail closed, and
the harness remains synthetic-only and isolated. The review report records scope, evidence,
exceptions, unresolved defects, and a pass/fail conclusion; any unresolved gate mismatch means
FAIL/NO-GO. This review is required before any real experiment and before a future release exception
is considered. The current approval authorizes isolated implementation/tests but is not a result or
sign-off. No reviewer, implementer, verifier, or approver is appointed here.

### Decisions still required before preregistration or real experiment execution

1. **Owner design acceptance:** approve, revise, or reject these exact request/result/event schemas,
   the experiment manifest authorization fields, the digest profile, and the stated fail-closed
   behavior. Approval in principle does not freeze them.
2. **Estimand and denominator:** approve whether the primary endpoint is joint answer correctness
   plus complete verified citations and define the eligible matched-pair denominator before arm
   outcomes are examined. The current proposal is paired E7-minus-E6 intention-to-treat over all
   preregistered eligible pairs.
3. **Non-release scoring:** approve how Phase 7 abstentions, invalid handoffs, Phase 6 failures,
   Phase 8 abstentions, provider errors, and pair mismatch exclusions enter each metric. Proposed
   default: valid abstentions/non-releases remain in the eligible-pair denominator and count as no
   joint answer-and-citation success; pair identity/configuration mismatches are retained but
   excluded under frozen pre-outcome eligibility rules.
4. **Persistence and authorization:** approve the location and control that makes the experiment
   manifest explicitly authorized and frozen, and decide whether the E6/E7 envelope can use a
   dedicated append-only artifact or requires a separately reviewed database schema/migration. No
   current component provides the complete authorization-to-Phase-7-run binding or immutable
   aggregate event guarantee.
5. **Independent sign-off:** select and appoint the independent reviewer and later implementation
   verifier through the project's role-appointment process. Appointment/review is authorized, but no
   people are identified or appointed; candidate identity handling remains subject to approved and
   verified safeguards.

Only after these decisions can the preregistration be frozen and a real experiment be considered.
The separately authorized synthetic-only implementation/tests may proceed within the constraints in
the test-matrix section; they do not satisfy or bypass any prerequisite for a real experiment.

Passing such tests would be evidence for independent conformance review, not authorization to run a
real experiment, release an answer, or start Phase 10.

## Remaining matched-pair prerequisites

1. Import and freeze one canonical MuSiQue-Ans dev snapshot with exact paragraph-to-document/chunk
   mapping, reviewed source-group policy, explicit Qdrant indexing, and reconciled graph projection.
2. Create complete, externally validated Phase 7 plans for every question and bind each to that
   snapshot. MuSiQue decomposition is not accepted automatically as a plan; record whether plans
   are question-only or decomposition-assisted.
3. Create graph assertions and evidence annotations independently of the hidden answer/support
   labels. All relevant paragraph spans must pass canonical source resolution and Phase 6
   verification for E7.
4. Use one stored source run/candidate pool for paired replay. Require
   `candidate_stream_matched=true`, same snapshot, exact query-plan ID/version, same hard budgets,
   same graph assertion IDs and same candidate evidence references. Preserve all exclusions and
   their reasons.
5. The Phase 9 eligibility utility requires explicit `snapshot_match`, `budget_match`, and
   `query_plan_match` values. No current orchestrator derives these fields or drives a genuine
   Phase 7-to-Phase 8 pair end to end.
6. Freeze Groq provider/model, generation and verifier versions, prompt, temperature, token cap,
   timeout/retries, seed, and effective request settings. The selected provider has not been called
   in this audit. Use identical Phase 8 settings in both arms and save per-arm raw claims, citations,
   verification outcomes, provider metadata, latency/usage, and final release decision.
7. Validate Phase 8 stored-handoff integration and the approved E6 adapter on a synthetic or
   separately approved fixture before the 20-question pilot. Phase 8 validation reports no live
   Phase 7 → Phase 8 fixture exercising published snapshot, graph assertion, Phase 6 result, and
   answer-ready run together.

The owner approved the no-general-exception policy on 2026-12-03. The isolated synthetic
implementation/tests are now complete, but E6/E7 remain blocked until the preregistration is
approved, independent review is complete, and all other prerequisites pass. Do not call Phase 7
replay alone a matched final-answer experiment. No real experiment or answer release is authorized.

## Mode A release policy and four-gate status model — OWNER-APPROVED (2026-12-03)

The owner approved **no general Mode A answer-release exception**. Mode A remains non-releasable and
its Phase 7 status remains `disabled_ablation`. The owner separately authorized isolated,
synthetic-only experiment-path implementation and conformance testing, plus independent review. The
bounded implementation and synthetic test execution are complete as recorded below; reviewer
appointment and independent gate-equivalence review are not complete.
Any possible future release exception requires a separate owner decision after independent evidence
review. These approvals do not modify Phase 8 requirements, the production validator/endpoint, or
production configuration.

These four statuses are separate; passing an earlier one does not imply a later one passes:

| Status | Meaning | Minimum evidence | Current state |
|---|---|---|---|
| **Experimental pair eligibility** | The preregistered E6/E7 pair satisfies identity and matching rules before outcome comparison. This is not evidence sufficiency or release permission. | Frozen experiment manifest; authorized arm-to-Phase-7-run mapping; same query, snapshot, plan/version, budgets, candidate stream, graph assertion IDs, and evidence references; all exclusions retained. | **Not established; no eligible pair run.** |
| **Post-controller verification completion** | Actual Phase 6 verification completed after the controller for the exact arm/run/evidence scope. It remains separate from Phase 7. | Persisted run/results; exact result-set coverage; verifier/effective-settings identity; timestamps and ordering; immutable binding to experiment, pair, arm, Phase 7 run, and evidence. Mode A retains original Phase 7 status `disabled_ablation`. | **Not established; no demonstrated experiment/arm binding.** |
| **Phase 8 conformance** | The experiment-only contract enforces every applicable Phase 8 validation, grounding, citation, abstention, configuration, and response requirement at least as strictly as required. | Requirement-to-enforcement trace; synthetic positive and negative tests; evidence the production route/configuration are unchanged; independent review of semantics and results. | **NOT DEMONSTRATED.** |
| **Answer-release eligibility** | A specific answer could be eligible only after valid handoff, required verification, canonical sources, claim-level citation/grounding checks, abstention rules, effective thresholds, and response validation all pass. Eligibility is not actual authorization or execution of release. | Per-run evidence for every requirement, exact effective settings, validated response, no failure/abstention, plus separate future owner authorization and authorized implementation. | **Mode A NON-RELEASABLE; no answer release authorized.** |

`PAIR_INELIGIBLE`, missing/partial/failed post-controller verification, Phase 8 nonconformance,
abstention, or any missing, mismatched, insufficient, invalid, or unverifiable evidence blocks
answer-release eligibility. Preserve each as a distinct outcome; do not reclassify failures or drop
them from the experimental record.

### Evidence required before any future release exception could be considered

These are prerequisites to consideration, not authorization by themselves:

1. **Frozen authorization and pair manifest:** Explicitly authorized experiment manifest with contract
   version, arm-to-run mapping, pair criteria, frozen plans/settings, and a trusted approval reference.
   Caller-supplied arm labels cannot establish authority.
2. **Complete evidence-scope inventory:** For every plan obligation, claim, and evidence reference,
   record graph-assertion binding, canonical source/span identity, and verification coverage. Generic
   or unbound required evidence fails closed. Graph-bound evidence coverage cannot be presumed; it
   needs a reconciled inventory.
3. **Handoff integrity:** Independently reconstruct the stored Phase 7 run and handoff; verify query,
   plan, complete-witness, sufficiency, contradiction/uncertainty, and evidence IDs. Preserve exact
   original `source_verification_status`; prove no mutation or relabeling.
4. **Post-controller event integrity:** Show separate Phase 6 events for both arms, bound to
   experiment/pair/arm/Phase 7 run and exact assertion/evidence/source set. Verify every expected
   result appears exactly once, completed after the controller under frozen verifier settings.
5. **Canonical-source provenance:** Independently resolve every used citation against canonical
   document, immutable snapshot, chunk/span, exact source text, hash, offsets, and lifecycle. Negative
   fixtures cover missing, withdrawn, cross-snapshot, hash/offset/text-mismatched, and unavailable
   sources.
6. **Claim-level Phase 8 checks:** Demonstrate complete claim-key coverage, exact claim/evidence
   binding, citation verification for required and critical claims, grounding, contradiction and
   uncertainty handling, and the approved citation threshold. Bind code/schema and effective
   configuration versions; do not lower or override Phase 8 settings.
7. **Abstention and fail-closed behavior:** Prove Phase 7 abstention skips generation and that missing,
   partial, duplicate, mismatched, insufficient, invalid, or unavailable evidence; verifier/provider
   errors; threshold failure; and malformed responses yield a non-release outcome with no answer
   text.
8. **Persistence and tamper evidence:** Specify canonical serialization and digest profile; prove
   event identity, idempotency, append-only history, interruption/retry behavior, and detection of
   alteration, deletion, or reordering. A digest stored beside mutable records is insufficient alone;
   the independent trust anchor and custodian must be identified and verified.
9. **Effective settings:** Independently capture and compare Phase 6, Phase 8, generation, citation
   threshold, budget, prompt, provider/model, retry, and timeout settings for both arms. Any mismatch
   or unapproved setting invalidates the pair or blocks release under the frozen protocol.
10. **Synthetic conformance evidence:** Positive fixtures for E6 and E7 and negative fixtures for all
    gate failures execute through the isolated contract. The normal endpoint, production
    configuration, and `AnswerHandoffValidator.validate()` remain unchanged and continue to reject
    Mode A.
11. **Independent sign-off:** A reviewer independent of design/implementation inspects the frozen
    requirement-to-test matrix, source/version/config digests, test outputs, raw event reconstruction,
    failures, and discrepancies. Any untested or weaker gate is no-go. A separate owner decision is
    still needed after review; tests do not authorize release.

### Independent review scope

The reviewer must independently assess handoff integrity and unmodified Phase 7 state;
canonical-source identity, exact provenance, and lifecycle; claim-level citation/grounding and
coverage denominators; abstention and all non-release branches; effective verification settings;
event identity, persistence, idempotency, and tamper detection; and fail-closed behavior for missing,
duplicate, mismatched, insufficient, invalid, or unavailable evidence. The review record must state
the contract/test versions, inputs, outputs, gaps, exceptions, and pass/fail conclusion. No reviewer
is appointed by this design.

### Independent synthetic conformance test matrix — AUTHORIZED, NOT EXECUTED

This matrix is a prospective specification, not test results. The owner has authorized isolated
experiment-path implementation and test execution, restricted to this boundary: non-routed,
experiment-only code; generated synthetic IDs, sources, claims, spans, assertions, and deterministic
or mocked outputs; and disposable, test-only storage. The harness must not use real MuSiQue records,
production databases/configuration, the normal answer endpoint, external or paid providers, or any
answer-release mechanism. It must not ingest/publish a dataset or snapshot or execute a real
experiment. Do not modify production validators, endpoints, settings, schemas, or migrations. Retain
inputs, expected outcomes, actual outputs, logs, and contract/source/config identifiers as review
evidence. If a step cannot remain within this boundary, stop and seek a separate owner decision.

| Phase 8 gate | Positive synthetic case | Negative synthetic case | Expected outcome | Required recorded evidence | Independent reviewer verification |
|---|---|---|---|---|---|
| **1. Handoff and plan validation** | E6 `ANSWER` handoff has original `disabled_ablation`, complete witness and all plan obligations; E7 fixture has `enabled`; both plans and run identities are structurally valid. | Missing/invalid handoff, incomplete witness, missing obligation, wrong plan/run binding, material contradiction, or E6 status rewritten as enabled. | Positive fixtures pass structural checks while preserving arm statuses. Every negative fails closed before downstream eligibility; no plan or status is repaired. | Frozen fixture JSON; schema/contract versions; original and loaded Phase 7 records; validation trace; failure code. | Independently validate fixture fields and reconstruct that the persisted Phase 7 records are unchanged; verify each negative is rejected at the intended gate. |
| **2. Canonical source resolution** | Synthetic citation resolves to exact active canonical document/snapshot/chunk/span with matching source hash, Unicode code-point offsets, and exact text. | Missing or withdrawn source, cross-snapshot reference, hash/text/offset mismatch, invalid Unicode boundary, or unavailable source. | Exact active source resolves; each negative returns invalid/unavailable and blocks dependent claims and eligibility. No normalization, offset repair, fallback source, or silent substitution. | Synthetic canonical source bytes/text; source and snapshot IDs; hashes; offsets; resolver result and reason. | Recompute hashes and slices independently; compare resolver output to fixture source and confirm all invalid cases remain non-resolvable. |
| **3. Evidence qualification and provenance** | Required claim references are unique, exact, provenance-bound, and the qualifying/citation sets agree by full evidence identity; relation evidence has the required assertion binding. | Generic/unbound relation evidence, missing/extra/duplicate reference, set mismatch, wrong assertion/source, or evaluation-only label injected. | Positive set qualifies with preserved provenance. Negative evidence is excluded or rejects the attempt; no Phase 6 result or support status is fabricated. | Full reference sets; claim/obligation mapping; assertion/source bindings; exclusion decisions; serialized evidence envelope. | Independently recompute set equality and obligation coverage; inspect payload for prohibited labels and verify every evidence identity resolves to its declared source. |
| **4. Post-controller Phase 6 verification** | For each synthetic `ANSWER` arm, a separate completed Phase 6 event occurs after its Phase 7 run and covers each required assertion/evidence item exactly once. | Missing, partial, duplicate, failed, pre-controller, wrong-arm/run/assertion, invalid-config, or insufficient event/result. | Positive event completes the post-controller gate only. Any negative fails closed and prevents Phase 8 conformance/eligibility. E6 original Phase 7 status remains `disabled_ablation`; E7 remains `enabled`. | Event ID; experiment/pair/arm/Phase 7 run IDs; timestamps; result IDs/classifications; verifier/version/settings digest; completeness reconciliation. | Rebuild event-to-run/result relationships from recorded fixtures; verify time ordering and exact coverage; compare original Phase 7 status before and after. |
| **5. Claim-level citation verification** | Every planned stable claim key has valid, relevant, canonical citations; all required and critical claims pass and citation coverage meets the frozen threshold. | Missing/extra claim key, wrong claim-to-citation mapping, unsupported or contradicted critical claim, unverified citation, incomplete coverage, or altered threshold. | Positive fixture passes claim/citation checks. Each negative is non-eligible with a specific failure reason; citation status cannot be inferred from Phase 7 verification. | Claim/citation records; stable keys; per-citation verification results; numerator/denominator; threshold and settings digest. | Independently recalculate claim coverage and thresholds; trace each citation to its claim and canonical source; check no Phase 7 field was populated from post-controller results. |
| **6. Abstention behavior** | A valid Phase 7 `ABSTAIN` is recorded as an observed arm outcome and bypasses generation; pair-level eligibility is evaluated separately. | Generation, answer text, or eligibility for release is produced after abstention; abstention is dropped from pair records. | Preserve `ABSTAINED`, with no generation or answer output. Retain pair and failure/outcome records; abstention cannot pass answer-release eligibility. | Phase 7 decision; branch trace; generation-call counter/trace; non-release outcome; pair denominator record. | Independently inspect execution trace and persisted outcome; confirm zero generation calls/output and retained denominator membership. |
| **7. Release eligibility** | A synthetic non-abstaining answer candidate passes every applicable handoff, source, evidence, Phase 6, claim/citation, settings, and response-schema gate. | Any upstream gate fails, required citation is absent, a critical claim is unsupported, response schema fails, or answer text appears on a non-eligible path. | Positive case may yield only `answer_release_eligibility=eligible` within the isolated test contract. It must not emit or release an answer absent separate authorization. Negative case is ineligible with no answer text. | Gate-by-gate decision record; validated synthetic response fixture; final eligibility and reason; evidence that no release endpoint/output was invoked. | Independently verify all preceding gates and response constraints; search all test artifacts for answer text on negative cases; verify no production/release path was called. |
| **8. Experiment/arm/run identity binding** | Frozen synthetic manifest binds one experiment and pair to distinct E6/E7 Phase 7 runs and their exact snapshot/plan identities. | Unknown experiment, altered manifest, arm swap, cross-pair/run ID, duplicate/replayed idempotency key with changed payload, or unapproved run. | Valid bindings proceed to the next gate. Every negative is rejected before verification or eligibility and retained as an unauthorized/mismatch outcome. | Manifest and digest; authorization fixture; pair/arm/run map; request identity; rejection reason. | Recompute manifest digest and independently join all IDs; attempt each cross-binding fixture and confirm no event/result is accepted under the wrong identity. |
| **9. Persistence integrity and tamper detection** | Synthetic verification results serialize into an ordered result-level hash chain and round-trip through disposable JSONL; chain verifies against an unchanged test checkpoint. | Alter, delete, reorder, duplicate, or cross-substitute records; alter an event and recompute its adjacent link; remove or replace the checkpoint. | Ordinary chain checks detect local edits and structural changes. Recomputing the altered record and all following links can restore self-consistency; an unchanged external checkpoint detects this, but replacing both data and checkpoint defeats it. | Canonical profile/version; ordered records; event/result inventory; chain digests; separately stored test checkpoint and mutation traces. | Reproduce canonical bytes, verify every link and expected binding, run all synthetic mutations, and distinguish self-consistency from independently trusted anchoring. The local test checkpoint is not an independently administered trust anchor; durable Gate 9 remains INCONCLUSIVE. |
| **10. Frozen effective settings and thresholds** | E6 and E7 use the same preregistered Phase 8 generation, verification, citation threshold, budget, prompt/model/provider, retry, and timeout digests; values meet approved requirements. | Any arm mismatch, missing/unknown setting, unapproved override, relaxed threshold, or digest/config mismatch. | Exact approved settings proceed. Any negative is rejected or the pair is ineligible; no default substitution or silent config repair. | Full effective settings snapshots; source/version IDs; digests; threshold calculation and pair comparison. | Independently recompute digests and compare every effective field across arms and against the frozen approved manifest; verify no runtime defaults were silently applied. |

### Phase 8 response requirement traceability — synthetic adapter only

The checks below apply only to ephemeral response fixtures passed to
`E6E7SyntheticAdapter.validate_response_fixture()` in
`apps/api/experiments/e6e7_synthetic/contract.py`. That method returns a summary with
`answer_response=None`, `answer_text=None`, and `answer_release_path_used=false`; it does not return,
persist, generate, or release the input fixture.

| Phase 8 response requirement | Existing source contract | Isolated adapter check | Synthetic negative case / result |
|---|---|---|---|
| Response shape and release schema | `apps/api/app/schemas/answers.py::AnswerResponse.validate_release` | `AnswerResponse.model_validate(payload)` plus outcome consistency; released fixtures must satisfy schema critical-claim/citation rules, while non-released fixtures cannot carry answer text. | Unsupported critical claim mislabeled `ANSWER_RELEASED`, or missing citation on a released fixture: rejected. |
| Arm, run, query, snapshot, mode, handoff version | `StoredAnswerHandoff` in `answers.py`; `AnswerHandoffValidator.validate()` in `answer_pipeline.py` | Compare response identity and mode to the selected `Phase7Attempt` and manifest; retain E6 status as `disabled_ablation`, E7 as `enabled`. | Wrong response run/mode/snapshot fails identity validation. |
| Frozen effective settings | `AnswerSettings` / response config version fields; synthetic `SyntheticSettings` and manifest digest | Require identical E6/E7 settings digest, equality to manifest, matching response generation/verification versions, verifier digest, assessment versions, and optional generation metadata digest. | Altered version/digest/coverage assessment fails settings or citation checks. No provider is invoked; generation metadata remains absent in fixtures. |
| Canonical evidence and source provenance | `AnswerSourceResolver.resolve()` in `apps/api/app/services/answer_pipeline.py`; `QualifiedAnswerEvidence` | Require response reference/qualification identity equality, resolve each exact quote through the existing Phase 8 resolver, and compare active status, source group, exact text, offsets, assertion/evidence IDs and post-controller result tuple. | Altered quote or missing/mismatched source fails closed. |
| Phase 7 versus post-controller Phase 6 | `QualifiedAnswerEvidence.phase7_verification`; `AnswerExecutionService._assess()` in `apps/api/app/services/answer_execution.py` | Bind response to an independently identified Phase 6 event and result chain. For E6, Phase 7 evidence fields remain null; for E7, Phase 7 result IDs/classifications must match the handoff and differ from the post-controller event result. | Missing Phase 6 event/result or a post-controller ID placed in Phase 7 fields is rejected. |
| Claim completeness and evidence sufficiency | `AnswerHandoffValidator._plan_claims()` and `AnswerExecutionService._assess()` | Require unique claim keys exactly matching the planned claim set; join each claim to citations/verifications; recompute lexical claim/citation status and evidence-count/source-group sufficiency. | Missing claim, citation, evidence, duplicate ID, or unreconciled status fails closed. |
| Citation completeness and binding | `ClaimCitation`, `ClaimVerificationResult`, and `AnswerResponse.validate_release` | Reconcile claim citation IDs to citations; citation IDs to result IDs; bind answer/claim/evidence IDs, exact quote, source, and verifier metadata. | Missing citation and inconsistent citation/verification links are rejected. |
| Citation threshold and assessment counts | `AnswerExecutionService._assess()`; `CitationAssessment` | Recompute citation count, verified count, invalid/irrelevant/unsupported/contradicted counts, coverage, threshold result, and configuration version. | Tampered coverage/counts or below-threshold coverage is rejected. |
| Grounding and response outcome semantics | `AnswerExecutionService._assess()`; `GroundingAssessment`; `AnswerResponse.validate_release` | Recompute supported/partial/unsupported/contradicted/uncertain totals and missing keys; require outcome to agree with grounding, citation, evidence, and abstention gates. | Supported/partial/unsupported/insufficient-evidence scenarios produce the expected release-eligible or non-release result; inconsistent outcome fails. |
| Abstention | `AnswerExecutionService.generate()` and `_failure()` | Require `ABSTAINED`, no post-controller event, no claims/citations/evidence/generation/answer text, and zero passing response gates. | Any evidence/event/payload on the abstention path is rejected. |
| No answer generation or release | `AnswerResponse` and production `/api/answers/generate` route | The adapter returns only conformance booleans and IDs; test fixtures use fixed synthetic text and never call a provider, endpoint, persistence store, or release path. | Assert output response/text are null and release path flag is false. |

**Demonstrated synthetic cases:** supported claim on both E6 and E7; unsupported wording; partially supported claim with insufficient count; Phase 6 `INSUFFICIENT` evidence with no citation; and Phase 7 abstention. Negative response tests cover missing post-controller verification, missing citations, quote/source mismatch, inconsistent threshold/counts, and an unsupported critical claim marked for release. These are schema/adapter conformance fixtures, not generated answers or actual Phase 8 executions.

**Limit:** `AnswerResponse` has no field for a distinct post-controller Phase 6 event. The synthetic wrapper binds that event separately. In E6, Phase 8's current `_assess()` semantics set `ClaimVerificationResult.proposition_assessment` to `INSUFFICIENT` when `phase7_verification` is absent, even when the separate post-controller event supports the source. The layer tests this separation and schema behavior but does not establish production execution-service equivalence or authorize a Mode A release path.

#### Mode identity, verification field separation, and fixture isolation

Every test artifact must preserve the original Phase 7 status: E6 is `disabled_ablation`; E7 is
`enabled`. Store actual downstream Phase 6 verification in a separately identified,
post-controller event bound to experiment, pair, arm, Phase 7 run, assertion/evidence/source IDs,
timestamp, and verifier/settings. Never copy its result into Phase 7 `source_verification_status`,
`phase7_verification`, or another field that represents controller-time evidence. Keep canonical
source validation, claim-level citation verification, and final release eligibility in their own
records/fields, as already specified in the proposed contract.

Use generated, non-MuSiQue question text, sources, IDs, spans, assertions, claims, and results. Run
only against disposable test fixtures and isolated persistence; no live corpus, annotation workspace,
historical submission, production database/vector/graph store, production configuration, normal API
route, generation provider, or released answer may be read or written. Test harness setup and teardown
must evidence this isolation. A fixture accidentally bound to a real project or production identity
invalidates the run and makes the result INCONCLUSIVE pending review.

#### Independent verdict criteria

- **PASS:** Every required positive case passes; every required negative case fails closed at the
  expected gate; all ten gates have independently reviewable evidence; Mode A/E7 identities and
  Phase 7 statuses remain accurate; no Phase 8 rule is weaker; fixture isolation is evidenced; and
  the independent reviewer signs a versioned report with no unresolved gate discrepancy. PASS is
  conformance evidence only; it does not by itself establish owner acceptance of the results or
  release permission.
- **FAIL:** Any positive case is rejected incorrectly; any negative case is accepted, repaired,
  relabeled, or produces answer text; any Phase 8 requirement is missing/weaker; any identity,
  provenance, persistence, setting, or status invariant is violated; or the harness touches a
  prohibited real/production resource. Record the failing fixture and block further claims of
  conformance until corrected and fully rerun within the approved synthetic-only boundary. Any scope
  expansion requires a separate owner decision.
- **INCONCLUSIVE:** A gate cannot be exercised or independently checked; required event/anchor/config
  evidence is unavailable; graph-evidence scope is not reconciled; implementation is absent; a test
  is skipped; or fixture isolation cannot be demonstrated. Do not treat INCONCLUSIVE as PASS or as
  satisfying a release prerequisite.

**Current status (2026-12-03):** The isolated contract and generated-fixture suite are implemented;
31 synthetic tests pass, including positive pair validation, ten-gate fail-closed cases, and
synthetic Phase 8 response-schema conformance. This is implementation-level test evidence only.
Durable persistence integrity, an independent trust anchor, execution-service response mapping for
Mode A, real corpus source resolution, and independent gate review remain **INCONCLUSIVE / NOT
DEMONSTRATED**. Gate equivalence remains
**NOT DEMONSTRATED**. No reviewer has been identified or appointed. Candidate identity collection
remains unauthorized until existing safeguards are approved and verified. Mode A remains
non-releasable.

### Independent validation without a production release path

**Possible for contract testing; full gate equivalence is not demonstrated.** The implementation is
isolated under `apps/api/experiments/e6e7_synthetic/contract.py`; it is not imported by the production
API, does not invoke the normal endpoint, and returns eligibility only. The focused suite is
`apps/api/tests/test_e6e7_synthetic.py` and uses generated fixtures plus disposable in-memory SQLite
source tables and a temporary event file. The existing validator and endpoint were not changed.
Passing these tests does not itself authorize answer release or create a release path. Independent
review and the unresolved integrity/response requirements remain outstanding.

### Owner decision and current disposition

The no-general-exception policy, bounded isolated synthetic implementation/testing, independent
review authorization, and requirement for a separate future release decision are **OWNER-APPROVED**
on 2026-12-03. Implementation is complete within that boundary and the focused suite reports 12
passed. No reviewer is appointed, and gate equivalence is **NOT DEMONSTRATED**. Mode A remains
non-releasable; E6/E7 remain blocked; Phase 10 remains blocked. Archive destination selection remains
deferred and is not part of this decision.

## Synthetic implementation clarifications and limits — recorded before coding

The approved synthetic-only authorization resolves the execution boundary, but two unresolved
contracts prevent this adapter from claiming complete Phase 8 gate equivalence or emitting a release
response. Use the following conservative, test-only handling; neither item establishes policy for
real runs:

1. **Mode A response representation:** `AnswerResponse` has no distinct field for a post-controller
   Phase 6 event, while `AnswerExecutionService._assess()` derives proposition assessment from
   `QualifiedAnswerEvidence.phase7_verification`. Reusing that field would misstate controller-time
   evidence. Therefore the isolated adapter may return only validation/eligibility state and reason
   codes; it must return no `AnswerResponse`, no answer text, and no `ANSWER_RELEASED` outcome for
   either arm. A positive synthetic gate-7 case tests eligibility calculation only. Existing
   `AnswerResponse` schema behavior may be tested separately with synthetic non-release fixtures,
   but this does not establish Mode A release-response equivalence. Any future schema/response
   mapping requires separate owner approval before it is designed or implemented.
2. **Synthetic digest profile and durable trust anchor:** the adapter now defines a test-only profile
   `e6e7-synthetic-event-chain-v1`: Pydantic JSON-mode values; UTF-8 without BOM; lexicographically
   sorted keys; compact separators; literal Unicode (`ensure_ascii=False`); non-finite numbers
   rejected; no trailing newline in each canonical record; SHA-256 over a domain prefix and those
   bytes. JSONL adds one LF after each record. Each result record binds event, experiment, pair, arm,
   Phase 7 run, verification run, assertion, complete result, effective Phase 6 settings digest,
   sequence, and previous-record digest. This profile is for synthetic conformance only and is not
   approved for real experiment records. A locally stored checkpoint detects a rehashed chain only
   while the checkpoint remains independently unchanged. A person who can rewrite both chain and
   checkpoint can make the altered chain verify; no protection against such an administrator is
   claimed. Real persistence integrity still requires owner-approved profile/custody and a genuinely
   independent anchor and verification procedure.

### Response-conformance test scope clarification — 2026-12-03

For the specifically requested isolated response-conformance tests, the harness may construct
ephemeral, deterministic synthetic `AnswerResponse` model fixtures, including a static synthetic
answer string solely where required to test `AnswerResponse.validate_release()`. These objects must
remain inside tests: do not invoke a generation provider, persist them, return them from the pair
adapter, expose them to a user, or record a real `ANSWER_RELEASED` event. The adapter result continues
to contain no response or answer text and `answer_release_path_used` remains false. Tests will also
exercise non-release responses for unsupported, partially supported, insufficient-evidence, and
abstention cases. This limited schema-conformance authorization does not establish that the actual
Phase 8 execution service can map Mode A's post-controller evidence into a valid released response;
the `phase7_verification`/`proposition_assessment` semantic gap remains unresolved.

Synthetic Phase 6 classifications, including `SUPPORTED`, appear only as explicitly marked generated
test-fixture values in disposable tests. They are not Phase 6 evidence, are not written to
application/live persistence, and cannot be supplied as trusted runtime request data. The adapter
accepts in-memory fixture contracts; Gate 9 writes canonical JSONL and a separate test checkpoint
only under pytest temporary storage. It does not implement a repository interface or durable event
persistence.

The implementation tests contract-level identity, source tuple, settings, event, claim/citation,
abstention, and fail-closed behavior. The disposable resolver exercises the actual Phase 8 source
resolver only against generated synthetic SQLite rows. Gate 9 now tests canonical serialization,
result-level event identity/provenance binding, append order, JSONL round-trip, and detection of
modification, deletion, reordering, duplication, and cross-arm substitution. It also demonstrates
that rewriting an event plus its adjacent digest and downstream links can make an unanchored chain
self-consistent, while an unchanged checkpoint detects it; replacing both chain and checkpoint
passes, as expected when one actor controls both. This does not demonstrate durable persistence
integrity or administrator-resistant protection. The tests do not demonstrate real canonical-source
resolution against a published MuSiQue corpus or Mode A `AnswerResponse` release equivalence. Durable
Gate 9 and response equivalence remain **INCONCLUSIVE**; overall gate equivalence remains **NOT
DEMONSTRATED** pending independent review and the other prerequisites.

### Isolated implementation and synthetic test record — 2026-12-03

- Added `apps/api/experiments/e6e7_synthetic/contract.py` and its package initializer. It validates
  synthetic E6/E7 pair identities, actual Phase 7 request/plan/handoff Pydantic models, witness and
  assertion bindings, matched candidate streams/budgets/settings, canonical source resolution,
  separate post-controller verification events, claim/citation evidence, abstention, and eligibility.
- Added `apps/api/tests/test_e6e7_synthetic.py`. The tests construct only generated text/IDs and
  disposable in-memory SQLite source tables using the existing Phase 8 resolver; Gate 9 JSONL and
  checkpoint cases use pytest temporary storage.
- Command: `apps/api/.venv/Scripts/python.exe -m pytest -q tests/test_e6e7_synthetic.py` from
  `apps/api`; result after Gate 9 hardening: **20 passed**. The suite includes positive E6/E7 pair checks and negative
  fail-closed tests mapped to gates 1–10.
- E6 remains `disabled_ablation`; E7 remains `enabled`; Phase 6 results are held in separate
  post-controller event objects. The adapter does not call `AnswerHandoffValidator.validate()` for
  the E6 handoff because its current policy rejects ablation and cannot represent downstream
  verification. The adapter applies the existing Phase 7 Pydantic contracts and existing lexical
  claim-verification function; this is not proof that the full production validator has equivalent
  behavior.
- No database migration or write, endpoint/provider call, real dataset access, ingestion, experiment,
  publication, or answer release occurred. Production validator, endpoint, and configuration were
  not edited for this task.

### Gate 9 chain hardening — 2026-12-03

- Added canonical synthetic event profile `e6e7-synthetic-event-chain-v1`, per-result chained
  records, canonical JSONL read/write, chain verification, and a separate test-checkpoint helper in
  `apps/api/experiments/e6e7_synthetic/contract.py`. The E6/E7 adapter now validates the complete
  ordered chain against its synthetic events and run/settings bindings.
- Focused command from `apps/api`: `.venv/Scripts/python.exe -m pytest -q
  tests/test_e6e7_synthetic.py -k gate_9` — **9 passed, 11 deselected**. This covers canonical
  Unicode/key-order serialization, JSONL round-trip, modification, deletion, reordering, duplication,
  cross-arm substitution, local event edits, and the event-plus-adjacent-digest rewrite threat.
- Existing focused synthetic suite: `.venv/Scripts/python.exe -m pytest -q
  tests/test_e6e7_synthetic.py` — **20 passed**.
- The chain is an ordinary unkeyed hash chain. The external checkpoint behavior is simulated only
  with a separate disposable test file; it is not a separately administered trust anchor. An actor
  controlling both data and checkpoint can rewrite both and pass verification. No production
  persistence, credentials, cloud service, archive, or live configuration was added or used.

### Phase 8 response-conformance implementation — 2026-12-03

- Added `E6E7SyntheticAdapter.validate_response_fixture()` in
  `apps/api/experiments/e6e7_synthetic/contract.py`. It validates an ephemeral `AnswerResponse`
  fixture against the actual Phase 8 Pydantic model, canonical source resolver, and lexical claim
  verification helper, then returns only `SyntheticResponseConformance` with the response and answer
  text fields fixed to null.
- The response traceability matrix above covers identity, Phase 7 status, separate post-controller
  Phase 6 binding, canonical provenance, claim/citation joins, evidence counts, exact citation
  coverage/threshold, grounding counts, outcome consistency, abstention, and release-schema checks.
  Effective settings are frozen by `SyntheticSettings.digest` and bound through the manifest and
  response configuration fields. The helper rejects generation metadata; no generation occurs.
- Tests include supported fixtures for both arms; unsupported claim wording; partial support because
  the synthetic evidence count is below the plan requirement; Phase 6 insufficient evidence; and
  Phase 7 abstention. Negative cases cover missing Phase 6 verification, missing citation, altered
  exact quote, inconsistent citation coverage, and unsupported critical claims marked for release.
- Focused command from `apps/api`: `.venv/Scripts/python.exe -m pytest -q
  tests/test_e6e7_synthetic.py -k "response_conformance or response_schema"` — **11 passed, 20
  deselected**. Full isolated command `... -m pytest -q tests/test_e6e7_synthetic.py` — **31
  passed**.
- **Count reconciliation:** an earlier owner-decision entry says the focused suite reported **12
  passed**, but the retained record does not provide its command, test selection, or case inventory.
  It cannot be established as a response-focused count or mapped to the later response selection.
  The later documented scopes are **11 passed / 20 deselected** for the response-focused selection
  and **31 passed** for the full suite. Preserve the earlier 12 as an unresolved historical result;
  do not relabel or overwrite it. No tests were rerun for this documentation review.
- The supported `ANSWER_RELEASED` response is a fixed test-only payload, validated in memory and
  discarded; it is never returned, persisted, sent to an endpoint, or shown to a user. No generation
  provider was called. This proves only conformance of the synthetic model fixture and adapter
  checks; it does not prove that `AnswerExecutionService` can safely map a real Mode A post-controller
  event to a released response. Mode A remains non-releasable and overall gate equivalence remains
  **NOT DEMONSTRATED**.

### Final architecture and evidence gap assessment — 2026-12-03

This assessment is based on source inspection only. No experiment, ingestion, generation, or answer
release was run. “Production” below means the ordinary enabled-Phase-7 `/api/v1/answers` path; it
does not mean that E6 is accepted by that path or that the isolated adapter has production
equivalence.

| Requirement / gate | Evidence in the actual production execution path | Evidence in the isolated synthetic implementation | Classification and remaining gap |
|---|---|---|---|
| Phase 7 handoff, plan, complete-witness, identity and abstention validation | `AnswerHandoffValidator.validate()` checks persisted run/query/snapshot/mode/handoff identity, answer-ready state, witness, externally supplied plan, obligations, and evidence bindings (`apps/api/app/services/answer_pipeline.py:174–292`). `AnswerExecutionService.generate()` returns non-release on Phase 7 abstention (`apps/api/app/services/answer_execution.py:65–115`). It unconditionally requires `source_verification_status == "enabled"` (`answer_pipeline.py:207–208`). | `E6E7SyntheticAdapter.validate_pair()` checks generated arm/run/plan/witness fixtures (`apps/api/experiments/e6e7_synthetic/contract.py:507–875`); response fixture validation repeats identity and handoff checks (`:877–930`). | **Partially demonstrated.** Ordinary enabled Phase 7 behavior is implemented; Mode A cannot pass the actual validator. E6 semantics are demonstrated only on synthetic fixtures. |
| Canonical source resolution and provenance | The production validator resolves each source and compares Phase 6 result tuples to canonical references (`apps/api/app/services/answer_pipeline.py:252–338`); `_assess()` checks source/citation and exact evidence (`apps/api/app/services/answer_execution.py:289–405`). The public route calls the normal service (`apps/api/app/api/answers.py:46–55`). | The adapter calls the existing resolver against generated, disposable SQLite fixtures and compares exact evidence/source tuples (`apps/api/experiments/e6e7_synthetic/contract.py:1000–1095` and `:877–1068`). | **Partially demonstrated.** Production implementation exists for the ordinary path; fixture behavior is synthetic. No published experimental MuSiQue corpus was checked, and population-level graph-bound evidence coverage is unverified. |
| MuSiQue-wide canonical corpus and graph-evidence scope coverage | No published experimental snapshot or run inventory was inspected; the production code supplies mechanisms but no population-level coverage result. | Generated fixtures cover selected graph-bound and source-resolution cases only. | **Unverified.** There is no complete per-question inventory of obligations, graph assertions, evidence references, source resolution, and post-controller result coverage for the experimental cohort. |
| Evidence qualification and Phase 6 results | `AnswerHandoffValidator.validate()` loads persisted verification results and requires them by configured policy, with identity tuple checks (`apps/api/app/services/answer_pipeline.py:232–338`). | Synthetic events and response qualifications are separately bound to arm/run/assertion/evidence/source/settings (`apps/api/experiments/e6e7_synthetic/contract.py:877–1068`). | **Partially demonstrated.** Production Phase 6 results are associated with Phase 7 handoff fields. A separate post-controller event is not consumed by production services. |
| Claim assessment and proposition semantics | `_assess()` derives `ClaimVerificationResult.proposition_assessment` from `item.phase7_verification` (`apps/api/app/services/answer_execution.py:394–400`) and applies evidence-count, contradiction, uncertainty and claim checks (`:408–500`). | Synthetic response validation checks claim-set coverage, classifications, evidence/citation joins, exact quotes and counts without returning the response (`apps/api/experiments/e6e7_synthetic/contract.py:1020–1240`). | **Partially demonstrated.** Standard Phase 8 behavior is implemented; using it for E6's separate post-controller result would misstate provenance or yield an insufficient proposition assessment. |
| Claim-level citation checks, citation threshold, grounding and release response schema | Production `_assess()` checks all planned claims, verified citation coverage and configured threshold (`apps/api/app/services/answer_execution.py:470–510`); `AnswerResponse.validate_release()` enforces release schema constraints (`apps/api/app/schemas/answers.py:330–364`). | Synthetic response fixture checks citations, threshold/count recomputation, supported/partial/unsupported cases and schema release constraints (`apps/api/experiments/e6e7_synthetic/contract.py:1080–1240`; tests `apps/api/tests/test_e6e7_synthetic.py:1124–1237`). | **Partially demonstrated.** Actual checks exist in production for the ordinary path. E6's response behavior has only synthetic model-fixture evidence; there is no service integration evidence. |
| Abstention, including no answer payload on Phase 7 abstain | The execution service handles Phase 7 abstention before provider generation and `_assess()` returns non-release when grounding/citation gates fail (`apps/api/app/services/answer_execution.py:65–115`, `:492–510`). | The adapter checks abstention with no event, claims, citations, generation metadata, or answer text (`apps/api/experiments/e6e7_synthetic/contract.py:917–954`; test `apps/api/tests/test_e6e7_synthetic.py:1171–1186`). | **Partially demonstrated.** Production behavior is present for regular Phase 7; E6/E7 contract-specific abstention semantics have synthetic-only evidence. |
| Experimental eligibility, E6/E7 arm identity and Phase 7 run binding | The production answer request contains a Phase 7 run ID and the route has no experiment/arm authorization check (`apps/api/app/api/answers.py:46–55`; request schema `apps/api/app/schemas/answers.py:189–196`). | Pair manifest, arm/run mapping and cross-arm binding are checked in the synthetic adapter (`apps/api/experiments/e6e7_synthetic/contract.py:507–875`; tests `apps/api/tests/test_e6e7_synthetic.py:942–951`). | **Demonstrated only synthetically.** No production experiment registry or access authorization exists; synthetic identity checks do not authorize a real run. |
| Original Phase 7 status versus post-controller Phase 6 event | Production handoff validation requires Phase 7 status `enabled` and consumes result IDs from that handoff (`apps/api/app/services/answer_pipeline.py:207–208`, `:232–248`). `QualifiedAnswerEvidence` and `AnswerResponse` expose no independent post-controller event field (`apps/api/app/schemas/answers.py:77–115`, `:291–329`). | The adapter keeps `phase7_source_verification_status` and `post_controller_event_id` separate and rejects Phase 6 data placed in Phase 7 fields (`apps/api/experiments/e6e7_synthetic/contract.py:288–309`, `:1000–1068`). | **Blocked.** The separation is modeled/tested synthetically, but production persistence and Phase 8 assessment cannot carry or consume it without a distinct contract and data path. |
| Effective settings and threshold binding | `AnswerSettings.configuration_digest` hashes the current answer settings, including citation threshold (`apps/api/app/core/answer_config.py:12–76`); `_assess()` reads the configured threshold (`answer_execution.py:492–500`). No experiment-specific immutable settings registry is present in the inspected execution route. | Synthetic manifest binds settings digests and checks cross-arm equality/response configuration (`apps/api/experiments/e6e7_synthetic/contract.py:507–875`, `:877–930`; Gate 10 test at `apps/api/tests/test_e6e7_synthetic.py:1111–1123`). | **Partially demonstrated.** Production computes a configuration digest; synthetic fixtures test frozen/equal settings. Approval, durable freeze and runtime enforcement for an experiment remain unverified. |
| Verification persistence and ordinary audit trail | `VerificationStore.finish_run()` inserts results and updates run state (`apps/api/app/db/verification_store.py:243–330`); `AnswerStore.save()` persists answer payload and trace (`apps/api/app/db/answer_store.py:39–177`); reverification appends trace rows (`:198–229`). Tables are defined in `apps/api/app/models/documents.py:269–310`, `:452–563`. | Gate 9 tests canonical JSONL and an event hash chain in pytest temporary storage (`apps/api/experiments/e6e7_synthetic/contract.py:322–480`; tests `apps/api/tests/test_e6e7_synthetic.py:952–1110`). | **Partially demonstrated.** Production persistence/audit rows exist, but those code paths do not establish append-only enforcement, cryptographic tamper evidence, or an independent trust boundary. Synthetic chain behavior is not production persistence. |
| Integrity against event mutation, deletion, reordering, duplication and cross-arm substitution | No experiment event-chain or independently protected checkpoint is implemented by the production stores/models inspected above. | Adversarial chain tests cover these mutations and the event-plus-adjacent-digest rewrite; the test checkpoint is a separate temporary file (`apps/api/tests/test_e6e7_synthetic.py:961–1109`). | **Demonstrated only synthetically** for ordinary hash-chain detection. **Blocked** for durable independent integrity: a party controlling both chain and checkpoint can rewrite both. |
| Independent durable administration, archive and trust anchor | No independently administered archive or trust anchor is configured in the inspected application persistence path. Phase 9.8 archive destination is deferred; key custodian and independent verifier are not appointed. | Only a disposable test checkpoint exists; no key, signature service, cloud archive or independent operator is used. | **Blocked.** No evidence demonstrates independent custody, immutable retention, independent audit preservation, or recovery. |
| End-to-end Phase 8 execution equivalence for E6 | The production route calls `AnswerExecutionService.generate()` and its production validator rejects Mode A; it has no experiment-specific post-controller event input (`apps/api/app/api/answers.py:46–55`; `apps/api/app/services/answer_pipeline.py:174–208`). | The adapter performs model/contract checks and returns summary-only `SyntheticResponseConformance`; `answer_response` and `answer_text` are fixed null (`apps/api/experiments/e6e7_synthetic/contract.py:288–309`, `:877–1240`). | **Blocked.** Synthetic contract/schema conformance is not production execution equivalence, and Mode A remains non-releasable under the owner-approved policy. |

#### Answers to the architecture questions

1. **Synthetic-only response requirements.** E6's `disabled_ablation` identity together with a separately identified post-controller Phase 6 event; binding that event to experiment/pair/arm/Phase 7 run/evidence/settings; applying response/citation/abstention consistency checks to a constructed `AnswerResponse`; and verifying these rules without executing or releasing an answer are evidenced only in the synthetic adapter. The full paired E6/E7 identity and frozen-settings contract is also synthetic-only. Ordinary response validation rules themselves are implemented in production, as distinguished above.
2. **Actual production enforcement.** For ordinary enabled Phase 7 runs, the `AnswerHandoffValidator`, canonical source resolver, `AnswerExecutionService.generate()`/`_assess()`, `AnswerResponse.validate_release()`, API route and PostgreSQL stores enforce the current handoff, evidence, claims, citation, abstention and response contracts. These do not enforce experiment authorization, an arm identity, the E6 post-controller event, or a durable experiment event chain. The answer route is not the synthetic adapter.
3. **Proposition assessment derivation.** Exactly at `apps/api/app/services/answer_execution.py:394`: `_assess()` sets `proposition_assessment=item.phase7_verification or self._insufficient_classification()`. This field is then persisted in `ClaimVerificationResult`; it must not be repurposed to carry downstream Phase 6 assessment.
4. **Required architecture for separate verification.** Add a distinct immutable post-controller Phase 6 event/record contract and persistence identity, bound to experiment, pair, arm, original Phase 7 run, snapshot, assertion/evidence/span, verifier configuration and result. Provide a separately authorized experiment-only consumer that passes both original Phase 7 status and the separate Phase 6 event into claim assessment. Carry the separate result ID/classification through an explicit schema/versioned provenance field or an experiment-only result wrapper; do not overload `phase7_verification` or `proposition_assessment`. The normal endpoint/validator remains unchanged, and the current no-general-exception policy still prohibits Mode A answer release. Production-path implementation would require a separate owner authorization and cannot be inferred from synthetic tests.
5. **Durable independent integrity.** Freeze the event serialization/digest/signature profile; store an authenticated terminal digest or signed manifest in an independently administered trust boundary; separate event writer, archive administrator/operator, key custodian and independent verifier; enforce append-only/immutable retention and independently preserve audit logs; record complete inventories and test restore/recovery. Verify key custody, trust-anchor provenance and restore results. A hash chain whose data and checkpoint share one administrator is insufficient. Current archive destination is deferred and no independent administrator/key custodian is identified, so this requirement is blocked.
6. **Independent review evidence for ten gates.** The reviewer must receive the exact reviewed source revision and changed-file diff; the gate-to-code/test traceability matrix; synthetic fixture schemas and expected outcomes; commands and captured results for the 31-test isolated suite (including the 9 Gate 9 and 11 response-focused cases); disposable-storage setup/cleanup evidence; per-gate positive and negative test inventory; source-resolution fixtures; Phase 7/Phase 6 identity and settings manifests; all Gate 9 mutation/deletion/reorder/duplicate/cross-arm and event-plus-adjacent-digest test cases; test checkpoint and threat-model limitations; production route/config/store comparison; proof that no provider, real dataset, real experiment, persistence, or release path was invoked; and a signed reviewer finding for each gate as pass/fail/inconclusive. Also provide the actual execution-service assessment field mapping and explain unresolved unsupported assumptions. An appointed independent reviewer is not yet available.
7. **Phase 9 exit blockers.** Phase 9.8 remains open: prospective v2 formal approval/effective date/freeze; role appointments and verified reviewer isolation; safeguards and access controls before candidate information; prospective 391 paragraph-ID / 400 pair / 20 plan coverage, source validation and adjudication/reconciliation; and owner/independent sign-off. E6/E7 additionally lack a canonical published corpus and validated plans, prospective annotation/Phase 6 evidence, a real post-controller consumer contract, preregistration and matched raw runs, independent Gate 9 anchoring, and independent review. See the execution tracker’s exit rows 1–18; none is closed by this synthetic assessment.

#### Smallest remaining actions for a defensible Phase 9.8 exit assessment

1. Complete governance prerequisites already tracked: appoint and accept the required roles; approve and verify safeguarded storage/access/retention controls before any candidate information; complete the independent reviewer assignment; and formally approve then separately freeze v2 only after its checklist closes.
2. Independently review and sign off the synthetic gate evidence and the demonstrated/partial/blocked classifications above. Keep Gate 9 independent anchoring explicitly open until an independently administered trust boundary and recovery evidence exist; archive deferral remains in force.
3. Complete prospective annotation, exact-source validation, disagreement adjudication, and 391-ID/400-pair reconciliation under released v2, with Phase 7 structural validation and final sign-off.
4. For any E6/E7 readiness claim, resolve graph-evidence scope and Phase 8 provenance architecture, then complete the separately governed corpus, verification, preregistration, matched-run and evidence requirements in the tracker. This is still not authorization for Phase 10 or Mode A release.
