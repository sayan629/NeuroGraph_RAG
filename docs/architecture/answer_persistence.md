# Phase 8 persistence

Migrations `0006` and `0007` are additive after `0005`. Revision `0006` adds nullable
`agra_runs.answer_handoff` and
creates `generated_answers`, `answer_claims`, `answer_evidence`, `answer_claim_evidence`,
`answer_citations`, `answer_claim_verifications`, and `answer_trace_events`. Revision `0007`
adds composite foreign keys that bind claim/evidence child rows to the same answer parent.
Revision `0008` backfills an answer-evidence row key and replaces the Phase 8 evidence table's
primary key because the canonical Phase 5 evidence identifier can legitimately appear in more
than one generated answer. Existing row contents are retained; the canonical identifier remains
available as a same-answer evidence reference.

The AGRA handoff column stores the compact Phase 7 answer-ready contract and Phase 6
verification IDs; it does not duplicate Phase 6 result bodies. Historical runs remain
NULL and are never rewritten. Generated answer records retain a versioned JSON response
snapshot plus normalized, foreign-keyed query indexes for claims, evidence, mappings,
citations, verification results, and trace events. Source bodies remain canonical in
Phase 4/6 tables; citation quote text is retained only as an auditable citation excerpt.

Each answer write is transactional. Generated answers are append-only; a later `/verify`
call returns a fresh check without mutating the original release record. Clients may send
`Idempotency-Key`; the stored key is scoped by run and answer configuration, so retries
with the same key return the previously stored response. Requests without a key create a
new immutable answer record.
