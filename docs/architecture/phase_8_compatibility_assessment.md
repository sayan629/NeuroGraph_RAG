# Phase 8 compatibility assessment

**Inspection checkpoint:** Phase 7 is committed as `c2da198` on `main`; the working tree was clean.
The development database reports migration head `0005`.

## Existing handoff and release boundary

Phase 7 returns `AGRARunResponse`, whose `run_id`, query/snapshot metadata and terminal decision wrap
`AGRAAnswerReadyHandoff`. The handoff contains the complete-witness assessment, sufficiency,
canonical qualifying/citation references, relation assessments, Phase 6 verification results,
contradictions, uncertainty and rationale. The Phase 7 `ANSWER` is answer-ready only. Phase 2's
normative release gate remains a separate check of every factual answer claim and citation.

The Phase 7 API returns the handoff in `POST /api/v1/agra/run`, but `agra_runs` persists only
`request_data` and `trace_data`; its history endpoint returns a summary. Neither a canonical run-ID
lookup nor the trace contains the complete handoff witness and verification results needed by Phase
8. Accepting the client-supplied handoff alone would make its witness and evidence assertions
untrusted.

**Minimal compatibility change required:** add a nullable `answer_handoff` JSONB field to `agra_runs`
in additive migration `0006`, populated only for Phase 7 `ANSWER` runs. Phase 8 will accept the
canonical AGRA run ID, read the server-persisted handoff and original request/plan, and then
re-resolve each span from PostgreSQL before use. Historical runs without a stored handoff fail
closed. This leaves prior rows intact and does not change Phase 7 decision semantics. The change is
necessary because the current run store otherwise has no authoritative handoff to consume.

## Provenance and verification compatibility

Canonical source identity remains the Phase 4 tuple `(snapshot_revision, document_id, chunk_id,
start_char, end_char)` plus the checked UUIDv5 alias. Phase 6's `CanonicalSourceResolver` can resolve
graph evidence IDs and assertions; Phase 7 can also include graph-independent retrieval spans with
no graph `evidence_id`. `DocumentStore.resolve_span` checks the normalized chunk interval, but does
not return original extracted-text slices. Phase 8 therefore needs a read-only resolver for generic
retrieval spans using PostgreSQL revision/chunk records and Phase 4 grapheme-aware normalization
mapping, while delegating graph references to Phase 6's resolver. No canonical Phase 1–7 ID or table
is replaced.

Phase 6's deterministic verifier assesses extracted graph relations, not arbitrary generated
claims. Phase 8 needs a separate claim-to-span verifier contract. Its deterministic lexical
baseline may reuse the same conservative relation-cue rules, but must report heuristic support as
un-calibrated and must not claim semantic entailment.

## Generation and frontend

The API has no configured text-generation provider or generation credentials. The optional
`research` extra includes LangChain/LangGraph packages but no provider adapter or selected model.
Phase 8 must default to an explicit provider-unavailable outcome, expose a provider protocol, and
use deterministic mock generation only in tests. No paid provider or secret is assumed.

The Next.js frontend currently contains only an infrastructure-status page, React Query provider,
and shared card styles. A small answer workflow can be added without replacing existing UI
conventions; actual browser rendering remains a separate validation check.

## Mathematical mapping and scope

The Phase 2 `ANSWER` is a checked final answer with claim-level source references. Phase 7's
approved answer-ready handoff is a pre-draft eligibility signal. Phase 8 will validate the handoff,
plan claims, resolve canonical text, generate bounded claim text, check every claim/citation, and
release only if the final gate passes. It will not retrieve additional evidence or modify Phase 2
mathematical records.

No incompatible canonical provenance schema was found. The only required Phase 7 compatibility
change is additive persistence of its existing answer-ready handoff. No Phase 1–7 research text or
behavior is otherwise in scope for modification. No Phase 9 work is authorized.

## Phase 8 implementation follow-through

The nullable `agra_runs.answer_handoff` bridge was implemented in revision `0006`. Revision
`0007` adds answer-scoped composite foreign keys. During persistence review, Phase 5 evidence IDs
were found to be reusable across answers, so revision `0008` gives each Phase 8 evidence row its
own primary key while retaining the canonical Phase 5 evidence ID as a source reference. The
primary-key transition backfills row identifiers and retains existing row contents. All three
revisions have been applied to the development database. The schemas and
source-span rules above remained compatible; no Phase 1–7 research records were changed.
