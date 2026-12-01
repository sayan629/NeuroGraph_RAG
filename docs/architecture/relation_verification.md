# Relation-level verification

`POST /api/v1/verification/relations/{relation_id}` loads the assertion and every associated Phase 5 evidence row from PostgreSQL. Each passage resolves independently through its canonical source tuple and receives its own immutable `verification_results` record. An aggregate never overwrites or replaces those individual results.

The returned `RelationSupportAssessment` lists every individual verification ID and exposes support, contradiction, insufficient, uncertain, and unavailable counts. Its contradiction object retains the passage IDs and source pointers involved in opposition. Its uncertainty object records ambiguous or uncertain verifier outcomes separately. The exact source text remains on each passage result so disagreement can be reviewed at its origin.

Aggregate classes follow these rules:

1. No active resolved evidence produces `SOURCE_UNAVAILABLE`.
2. At least one supported and one contradicted passage produces `MIXED`.
3. Support without contradiction produces `SUPPORTED`, while uncertainty and insufficiency remain visible in component counts.
4. Contradiction without support produces `CONTRADICTED`.
5. All active evidence classified insufficient produces `INSUFFICIENT`.
6. Other combinations produce `UNCERTAIN`.

No majority vote, source count, or graph extraction confidence removes a minority contradiction. Time/scope adjudication is not implemented. Distinct Phase 4 `source_group` values are used only for a documented diversity feature; they do not prove source independence. Withdrawn sources remain in history but are unavailable to the active aggregate.

Each relation verification run snapshots its verifier/configuration identity, evidence results, aggregate, and audit events. Repeating a request with the same idempotency key and payload returns that run; reusing the key for a different payload returns a conflict. A new run preserves earlier conclusions and histories.
