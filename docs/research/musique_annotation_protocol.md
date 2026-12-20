# MuSiQue Manual Annotation Protocol

**Status:** Proposal for a small manual pilot only. No annotations were created in this audit.
**Pilot:** the verified `dev_smoke_20.jsonl` subset (20 questions).

## Pilot material and scope

The smoke manifest contains 20 questions: 11 with two decomposition steps, 3 with three, and 6 with
four. Its questions refer to 400 paragraph occurrences, 55 of which carry MuSiQue's
`is_supporting=true` label. There are 391 distinct `(title, exact paragraph text)` pairs in those
contexts. Every question has 2–4 labeled supporting paragraphs. These counts are annotation workload
facts, not evidence that every support paragraph contains a sufficient sentence or graph relation.

Run this as a **provided-context retrieval/controller pilot with externally supplied reviewed
plans**, not as evaluation of automatic query planning. The plan author may see the original
question and decomposition subquestion strings, but not decomposition answers, `paragraph_support_idx`,
answer aliases, or `is_supporting` flags. Record this assistance as `plan_source=question_plus_decomposition_questions`.
Do not pass decomposition answers or support indexes to Phase 7. If a question-only plan is later
used, record it as a separate plan condition.

The runtime corpus contains every context paragraph from the smoke set, including distractors.
Graph annotation must apply to all 391 distinct paragraph texts using the same procedure. Annotators
must not see answer labels or support flags while creating graph facts; otherwise a graph containing
only gold supports would leak the expected evidence into retrieval. Keep MuSiQue's answer and support
labels in an evaluator-only file outside the indexed corpus, graph annotations, AGRA plan payload,
and provider prompts.

## Proposed annotation records

Keep three versioned JSONL ledgers, keyed by stable IDs, rather than combining runtime graph facts
with gold answer/evidence labels.

### 1. Reviewed query plan (`question_plans.jsonl`)

```json
{
  "schema_version": "musique-reviewed-plan-v1",
  "question_id": "<original MuSiQue id>",
  "source_dataset_sha256": "<raw JSONL SHA-256>",
  "question_text_sha256": "<exact question UTF-8 SHA-256>",
  "plan_source": "question_plus_decomposition_questions",
  "review_status": "adjudicated",
  "annotation_version": "<guideline release>",
  "reviews": [
    {"reviewer_id": "<id>", "decision": "accept|revise|reject", "notes": "<audit note>"}
  ],
  "adjudication": {"reviewer_id": "<third reviewer>", "decision": "accept", "notes": ""},
  "agra_query_plan": {
    "plan_id": "<UUID>",
    "snapshot_revision": "<UUID assigned after import>",
    "plan_version": "musique-plan-v1",
    "validator_name": "human-adjudicated",
    "validator_version": "<guideline release>",
    "complete": true,
    "entities": [
      {"entity_key": "e1", "canonical_name": "<entity>", "aliases": [], "entity_id": null}
    ],
    "relations": [
      {
        "relation_key": "r1", "subject_key": "e1", "predicate": "<directed relation>",
        "object_key": "e2", "qualifiers": {}, "assertion_id": null,
        "evidence": {
          "min_supporting_passages": 1, "min_distinct_source_groups": 1,
          "required_source_groups": [], "require_canonical_source_spans": true
        }
      }
    ],
    "plan_metadata": {"dataset": "musique-ans", "plan_source": "question_plus_decomposition_questions"}
  }
}
```

This maps to Phase 7 `AGRAQueryPlan`, `AGRAEntityRequirement`, `AGRARelationRequirement`, and
`AGRAEvidenceRequirement`. A validator value is provenance metadata; it does not establish reviewer
identity cryptographically. The real snapshot UUID and assertion IDs are filled only after those
canonical records exist. Reject plans with unresolved entity aliases, missing directed relations,
unsupported qualifiers, incomplete obligations, or evidence requirements that cannot be checked.

### 2. Blind paragraph graph annotation (`paragraph_graph_annotations.jsonl`)

```json
{
  "schema_version": "musique-reviewed-graph-v1",
  "source_paragraph_id": "<prepared stable paragraph ID>",
  "source_text_sha256": "<exact paragraph UTF-8 SHA-256>",
  "title": "<original title>",
  "annotation_version": "<guideline release>",
  "review_status": "adjudicated",
  "entities": [
    {
      "entity_key": "e1", "surface": "<exact text>", "entity_type": "<type>",
      "start_offset": 0, "end_offset": 1, "offset_unit": "Unicode code points"
    }
  ],
  "relations": [
    {
      "relation_key": "r1", "subject_entity_key": "e1", "predicate": "<directed relation>",
      "object_entity_key": "e2", "qualifiers": {},
      "evidence": [{"start_offset": 0, "end_offset": 1, "exact_text_sha256": "<sha256>"}]
    }
  ],
  "reviews": [{"reviewer_id": "<id>", "decision": "accept|revise|reject"}],
  "adjudication": {"reviewer_id": "<third reviewer>", "decision": "accept", "notes": ""}
}
```

Offsets here are half-open code-point intervals in the exact unmodified paragraph text. Evidence
must be the smallest complete sentence or clause that supports the relation; do not use the whole
paragraph by default. Store relation polarity, time, scope, and other relevant qualifiers explicitly.
Create candidate triples only as hypotheses. An assertion is importable only after human review,
exact-span validation, and adjudication. Preserve rejected, uncertain, and conflicting candidates
in the annotation ledger; do not promote them as accepted facts.

After corpus publication, translate each paragraph-relative interval through the canonical
document/chunk map into normalized chunk offsets and Phase 4 original-text offsets. The promoted
Phase 5 rows are `graph_entities`, `graph_entity_mentions`, `graph_relation_assertions`, and
`graph_relation_evidence`. Place `annotation_record_id`, reviewer/guideline version, adjudication
status, and annotation hash in `extractor_metadata` as a provenance pointer; retain the complete
append-only review history in the ledger. Queue the same stable projection events through the Phase 5
Neo4j outbox.

### 3. Evaluation-only labels (`support_labels.jsonl`)

```json
{
  "schema_version": "musique-support-label-v1",
  "question_id": "<original MuSiQue id>",
  "source_paragraph_id": "<prepared paragraph ID>",
  "original_paragraph_index": 0,
  "is_supporting_in_dataset": true,
  "source_dataset_sha256": "<raw JSONL SHA-256>",
  "label_role": "evaluation_only"
}
```

The support label belongs to a **question/paragraph occurrence**, not globally to a paragraph. Keep
it separate from graph assertions and runtime evidence. Add an adjudicated `gold_evidence_span` only
after human sentence-span review; include paragraph-relative start/end offsets, exact quote hash,
reviewer, guideline version, and adjudication. Never infer that span from the paragraph-level flag.

## Review workflow and quality controls

1. Freeze the raw source checksum, smoke manifest checksum, annotation guidelines/version, relation
   vocabulary, title/source-group handling, and plan source condition. The 20 examples remain nested
   inside the previously selected 500; this pilot is not statistically conclusive.
2. Two plan reviewers independently create one complete Phase 7 plan per question. They record
   entity keys, aliases, directed relation predicates/qualifiers, and passage/source requirements.
   They do not copy decomposition answers or supporting paragraph indexes. Compare plan obligations
   and resolve all disagreements with a third adjudicator.
3. Two graph reviewers independently annotate entity mentions and relation candidates over all 391
   unique context paragraphs, blinded to MuSiQue answers, support flags, and question decompositions.
   A reviewer sees only paragraph title/text and the frozen annotation guidelines. Include distractor
   facts under the same rules. Adjudicate accepted, rejected, uncertain, and conflicting relations.
4. For every accepted relation used by an experiment, annotate one or more exact sentence/clause
   evidence spans. Verify source text hash, bounds, exact slicing, canonical snapshot/document/chunk
   identity, normalized-to-original mapping, and exact original excerpt. Keep support-label review as
   an independent comparison step.
5. Compare the dataset support labels to reviewed relation/span coverage only after annotation is
   frozen. Preserve false positives, missing supports, unmatched paragraphs, and conflicting evidence;
   do not repair dataset labels silently.
6. Before annotation, preregister agreement measures and minimum quality gates. Report entity span
   agreement, relation triple/qualifier agreement, plan obligation agreement, exact-span agreement,
   adjudication counts, and unmatched/uncertain rates. Do not choose quality thresholds after seeing
   the results.
7. Validate every accepted `agra_query_plan` against the Phase 7 schema, then bind it to the actual
   published snapshot. Re-run Phase 6 source-span verification on promoted relation evidence. Keep
   the complete annotation ledger hash and promoted assertion/evidence ID map in the import audit.

No hand annotation should be synthesized from MuSiQue labels or automatic extraction. This protocol
does not authorize ingestion, paid provider calls, experiments, or Phase 10.
