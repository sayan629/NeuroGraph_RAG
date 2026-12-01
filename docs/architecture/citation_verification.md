# Citation verification

A citation maps `claim_id → evidence_id → (snapshot, document, chunk, source_span, offsets)`.
Phase 8 re-resolves the tuple with the Phase 5 graph resolver or validates generic Phase 4
chunk/source records. It checks publication and withdrawal state, normalized chunk digest,
stable source-span alias, normalized-to-original offset mapping, and exact original quote.
The request body never supplies quote text; any expected quote comes from persisted records.

For each claim/evidence pair, the baseline checks explicit relation endpoints and cue,
polarity, temporal qualifiers, and whether the generated sentence expresses the planned
endpoints and cue. Outcomes include supported, partially supported, unsupported,
contradicted, uncertain, and invalid citation. Citation presence alone does not imply
support. Contradictory and uncertain Phase 6 results remain visible and prevent release
when they apply to a required relation.

The lexical verifier is not semantic entailment. It can reject valid paraphrases and may
miss complex language, coreference, scope, or negation outside its configured patterns.
Thresholds are versioned but uncalibrated. No page number or public URL is generated.
