# Citation metrics

No experiments or benchmark scores are reported here.

- Citation precision = relevant and source-valid citations / all generated citations.
- Citation recall = required gold claim-source links covered by a verified citation / all gold claim-source links.
- Citation coverage = factual claims with at least one verified citation / all factual claims.
- Citation correctness = citations whose canonical span and relation support both pass / all cited references.
- Contradiction detection rate = annotated contradictory claim-source pairs flagged contradictory / all annotated contradictory pairs.

Compute per query, then macro-average across queries. A citation is source-valid only when
snapshot, document, chunk, source-span alias, offsets, source status, and exact quote resolve.
Semantic relevance requires human annotation for the lexical baseline; do not equate lexical
cue matches with entailment. Report micro counts alongside macro means and include abstentions.
