# Phase 8 — Grounded answer generation and citation engine

## Scope and phase boundary

Phase 8 consumes a persisted Phase 7 answer-ready run. Phase 7's `ANSWER` still means
that the answer-ready gate passed; only Phase 8 can produce `ANSWER_RELEASED`. Phase 8
does not retrieve new evidence, revise the external query plan, repair source provenance,
or run Phase 9 evaluation.

## Phase 7 handoff contract

The handoff envelope binds schema version, AGRA run, query ID and text, snapshot, mode,
terminal decision, decision stage, full Phase 7 handoff, and Phase 6 verification result
IDs. It is written atomically with each new AGRA run to nullable `agra_runs.answer_handoff`.
The handoff's verification result bodies are not copied; Phase 8 reloads them from the
canonical Phase 6 verification store. Existing rows remain NULL and are rejected as
unavailable rather than reconstructed from incomplete traces.

Before generation, Phase 8 checks the run identity, `ANSWER`/`answer_ready` contract,
source-verification mode, complete-witness gate, every required relation, the externally
validated plan, assertion bindings, snapshot consistency, evidence/citation reference
equality, Phase 6 outcomes, and canonical source spans. Mode A is rejected by default.
ABSTAIN is persisted as an explicit Phase 8 abstention without calling a provider.

## Mathematical mapping

Phase 2 defines controller action selection, transition, sufficiency, the stopping rule,
and `ANSWER`/`ABSTAIN`. These definitions remain unchanged. Phase 7's `ANSWER` is the
precondition `C_t >= tau_C`, `U_t <= tau_U`, and complete-witness gate `W_t = 1`; it
represents a handoff only. Phase 8 maps a validated witness and required relation set to
planned claims `P`, generates a draft `D` from eligible evidence `E+`, and evaluates
claim support `G(D,P,E+)` plus citation validity `K(D,E+)`. Release is:

`RELEASE = valid_handoff AND all_required_claims_supported AND citation_gate_passed`

Otherwise Phase 8 records an abstention or failure outcome. Phase 8 does not alter the
Phase 2 policy, action space, reward, transition model, or stopping definition.

## Evidence and claims

Claims derive only from each relation in the exact plan selected by the complete witness.
Each claim keeps its plan and relation keys, structured proposition, required passage and
source-group counts, assertion bindings, and criticality. Evidence includes source tuple,
exact text re-resolved from canonical Phase 4 records, source group, retrieval metadata,
Phase 6 classification/result ID, contradiction and uncertainty flags, eligibility, and
exclusion reason. Contradictory or uncertain evidence remains auditable but cannot be
used as qualifying support. Source independence is measured by canonical source group,
not chunk count.

## Generation and security

The provider protocol supports an unavailable default, deterministic test mock, and an
optional OpenAI-compatible JSON endpoint usable with local or hosted services. No paid
provider is assumed. Credentials are never returned in config or logs. Retrieved text is
marked untrusted in the prompt. The provider must emit exactly one claim for every planned
key and cite only evidence IDs supplied for that claim. Provider output never supplies
authoritative provenance.

## Verification and release

The deterministic baseline checks relation endpoints, an explicit predicate cue, polarity,
and temporal qualifiers in the exact canonical span. The generated sentence must also
contain the planned endpoints and relation cue. Evidence-count and distinct-source-group
requirements are checked independently. Invalid evidence IDs, missing/duplicate claims,
unsupported claims, material contradiction, uncertainty, or inadequate citation coverage
prevent release. Every final sentence is assembled from verified claim sentences with
numbered references mapped to immutable source tuples and exact quotes.

This verifier is a conservative lexical baseline, not a semantic entailment model.
Its scores and thresholds are not calibrated. Human evaluation and NLI/LLM verification
remain optional future research; no performance claim is made.

## API and UI

The API exposes `POST /api/v1/answers/generate`, `POST /api/v1/answers/verify`, answer
history/list, claims, citations, trace, config, and health endpoints. The request accepts
only a canonical AGRA run ID; an optional `Idempotency-Key` header supports safe retries.
The minimal frontend lets a researcher submit that ID and
inspect status, claims, exact evidence quotes, provenance offsets, uncertainty,
contradictions, and trace. Browser rendering needs manual verification.

## Phase 2 to Phase 8 release mapping

| Phase 7 handoff field | Phase 8 use | Phase 2 meaning |
| --- | --- | --- |
| Complete witness and plan ID | Select required claims and obligations | Complete-witness stopping gate |
| Qualifying evidence and citations | Canonical source qualification | Evidence state `E_t` |
| Phase 6 result IDs | Verify per-span classification | Verification state `V_t` |
| Sufficiency, uncertainty, contradictions | Release rationale and safety gate | `C_t`, `U_t`, stopping thresholds |
| `ANSWER`, `answer_ready` | Permission to attempt generation | Controller stop, not final release |
| Phase 8 grounding and citation pass | `ANSWER_RELEASED` | Downstream answer-quality condition |

See [pipeline](answer_generation_pipeline.md), [claim model](claim_model.md),
[citation verification](citation_verification.md), and [persistence](answer_persistence.md).
