# Phase 9.8 Protocol Supersession Decision — Owner Approval Recorded

**Project:** NeuroGraph-RAG  
**Decision status:** Owner-approved prospective supersession; effect pending formal v2 release  
**Prepared:** 2026-12-02  
**Documents:** `musique-annotation-guidelines-v2` and `musique_annotation_protocol.md`

## Owner decision — 2026-12-02

> I approve the prospective protocol supersession exactly as stated. `musique-annotation-guidelines-v2.md` will supersede `musique_annotation_protocol.md` once v2 receives formal approval and an effective date. The older protocol must remain unchanged as a historical record. No retrospective reclassification of existing submissions is permitted.

This decision approves the supersession direction, not v2 itself. Supersession takes effect only after formal v2 approval and its effective date. Until then, v2 remains DRAFT and does not authorize annotation under v2.

## Consequences and preserved recommendation

The approved direction is that v2 becomes the prospective annotation standard for future MuSiQue smoke-cohort annotation upon its formal release. The older protocol remains a historical design record. It must not be deleted, rewritten, or silently amended. Where it conflicts with the released v2 standard, preserve the old text and refer prospective reviewers to the released v2 standard and release record.

Supersession should govern future annotation instructions and decisions. It should not delete, rewrite, or silently amend the older protocol. Retain the older file as a historical design record that explains the earlier proposed workflow. Where it describes a requirement that conflicts with the released v2 standard, mark the conflict in a later, separately approved documentation action or in the release record; do not retroactively change what earlier reviewers were asked to do.

## Conflicts requiring an explicit prospective rule

| Topic | Older protocol | Current v2 / implementation status | Recommended prospective resolution |
|---|---|---|---|
| Plan origin (`plan_source`) | The plan examples require `plan_source=question_plus_decomposition_questions`, including in plan metadata. | The local Plan model has no `plan_source` field. V2 documents that limitation and omits the field from the local contract. | For the current CLI workflow, do not require or claim a `plan_source` field. If plan-origin provenance is later required, approve and implement a separate schema/workflow extension before using it. |
| Decomposition subquestions | The protocol proposes that a plan author may see decomposition subquestion strings and record their use. | The current question view does not expose decomposition subquestions. V2 instructs reviewers to use materials actually present in their workspace and not infer what historical reviewers saw. | Govern prospectively by the actual released reviewer interface. Do not claim decomposition-assisted review unless the released workflow provides and records it. A future decomposition-assisted workflow needs separate approval and documentation. |
| Evidence/support labels | Protocol examples place `is_supporting_in_dataset` and `label_role: evaluation_only` in an evidence annotation object. | V2 prohibits exposing answers, support flags, and other evaluation labels in reviewer views or copying them into annotation, retrieval, or graph records. | Keep dataset labels in a segregated evaluator-only artifact, outside human annotation ledgers and runtime/indexed data. Compare labels with reviewed evidence only after independent annotation is frozen, under the evaluation protocol. |
| Quote hash | Protocol's proposed gold evidence span includes an exact quote hash. | The local evidence schema supports `start`, `end`, and `quote`, validates paragraph provenance hashes and exact source slicing, and has no excerpt/quote hash field. | Require the supported exact source slice and paragraph provenance validation. Do not require or claim a quote-hash field unless a separately approved schema and validator change adds it. |
| Quality thresholds | The older protocol calls for preregistered minimum quality gates and says not to select thresholds after seeing results. The quality-control note also asks reviewers to agree on thresholds before review. | The owner-approved prospective v2 methodology requires 100% coverage of 391 paragraph IDs, 400 question–paragraph pairs, and 20 plans per reviewer, plus 100% exact source validation; agreement reporting is descriptive-only for this smoke pilot, with no numerical semantic pass/fail thresholds or confidence intervals. | Once v2 is formally released, its integrity gates and descriptive-only agreement policy govern the 20-question pilot. Do not import unspecified or numerical semantic thresholds from the older protocol. Any additional threshold requires a prospective owner decision before annotation. |

## Governance and historical preservation

The proposed supersession is prospective only. Reviewer A, Reviewer B, adjudicator, and other historical submissions retain their original guideline metadata, authorship, timestamps, records, snapshots, and SHA-256 inventories. Do not relabel earlier work as v2, retroactively apply v2's matching method, or treat analysis of those drafts as preregistered agreement. Any historical comparison remains exploratory and retrospective.

The older protocol remains preserved as a historical document even if it ceases to govern future annotation. Supersession does not itself freeze v2, change schemas or application behavior, authenticate reviewer identities, assign reviewers, or authorize cohort ingestion, graph promotion, E6/E7, or Phase 10.

## Decision state

The supersession decision is resolved. Formal approval and effective date for v2 remain pending. The prior conflict analysis remains prospective guidance for reconciling future instructions; it does not change implementation contracts or historical records. No source code, schema, validator, reviewer record, historical protocol, or dataset was changed to record this decision.
