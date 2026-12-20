# MuSiQue annotation quality control

1. Before review, agree on guidelines, predicate vocabulary, claim keys and quality thresholds. Keep answers, decomposition and support flags outside reviewer views.
2. Two reviewers independently annotate each question plan and each paragraph in separate copies. Compare claim coverage, alternative paths, exact offsets, entity identities and directed relation triples with qualifiers. Preserve both submissions before exposing either reviewer to the other’s decisions.
3. Require a separate adjudicator for disagreements. Record the competing IDs, retained IDs, and rationale. Preserve contradictory source evidence when both excerpts are relevant. Explain why a path or relation is retained, revised or excluded. Record a new review when the underlying record changes.
4. Compile one approved plan per question with alternatives in its paths and one or more approved review records per paragraph. Validation checks input digests, schema fields, unique IDs, known question and paragraph membership, source hashes, offsets and exact quotes, registered independent reviewers, coverage, same-claim contradictions, and reference integrity across entities, relations, plans and spans.
5. Review the report manually. A valid ledger still needs scrutiny for semantic support, independent work, conflicts expressed under different claim keys, and guideline compliance. Measure agreement only against actual pre-adjudication decisions using preregistered units and denominators. The validator leaves agreement unset.

## E6 and E7 handoff

After human adjudication, freeze the plan and candidate ledger. Both modes need the same ordered candidate evidence, source pointers, graph assertion identities and hop requirements. E6 omits source-span verification and E7 enables it. Record and exclude invalid or unmatched pairs under the frozen protocol. A later controlled step must establish exact canonical span mapping and validate Phase 7 plan compatibility. Mode A and answer release remain subject to the existing blockers. The pilot is a workflow check.
