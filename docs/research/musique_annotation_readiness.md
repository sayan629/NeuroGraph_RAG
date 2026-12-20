# MuSiQue Annotation Readiness

**Status:** No benchmark rows have been annotated in this workspace. This document defines what
the local preparation output can establish and what remains necessary before E6/E7 evaluation.

## What preparation preserves

The preparation report records, for each sampled question, the source support paragraph indexes
and flags, the number of labeled supporting paragraphs, and available MuSiQue question-decomposition
step references. It also reports how many questions have multiple support paragraphs and whether
decomposition metadata is present. The full raw question object remains in the sample manifest.

These fields support audit and later annotation. A decomposition is not a validated query-to-hop
plan and must not be supplied to Phase 7 as one without separate validation. A `is_supporting` flag
is a paragraph-level dataset label; it does not assert a particular graph relation, entity mapping,
or exact sentence that proves a claim.

## Work still required before E6/E7

1. Publish and freeze an immutable MuSiQue corpus snapshot through the authorized ingestion path.
2. Map every sampled source paragraph occurrence to document revision, snapshot, chunk, and canonical
   source-span IDs while preserving the source paragraph key and exact text checksum.
3. Annotate entities and relations needed for graph assertions. Record annotator, guideline version,
   provenance, and adjudication for ambiguous cases. Do not infer graph assertions from paragraph
   titles or question decomposition alone.
4. Annotate exact evidence sentence spans within supporting paragraphs, then verify each span against
   the original document text and published source-span contract. Record failures and unmatched
   paragraphs explicitly.
5. Build validated query-to-hop plans with required entities, relations, and evidence requirements.
   Preserve them as separately reviewed annotations; do not silently derive complete-witness plans
   from the dataset's decomposition.
6. Confirm both verification modes receive matched evidence streams and graph assertion identities.
   Freeze generation model and settings, and predeclare pair exclusions for invalid or unmatched
   evidence before execution.

The generated `reports/annotation_readiness.json` lists the question-level source fields and marks
relation, entity, and exact sentence-span annotations as unavailable. Counts in this report are
mechanical readiness counts, not measures of annotation quality or benchmark performance.

## Proposed reviewed annotation record

The following is a design proposal only. It is not generated as ground truth, inserted into a
database, or consumed by the current controller:

```json
{
  "schema_version": "musique-reviewed-hop-annotation-v1",
  "question_id": "<original MuSiQue id>",
  "review_status": "pending",
  "reviewer_id": null,
  "guideline_version": null,
  "query_to_hop_plan": {
    "required_entities": [],
    "required_relations": [],
    "evidence_requirements": [],
    "steps": []
  },
  "evidence_annotations": [
    {
      "source_paragraph_id": "<preparation key>",
      "original_paragraph_index": 0,
      "is_supporting_in_dataset": true,
      "sentence_start_offset": null,
      "sentence_end_offset": null,
      "offset_unit": "Unicode code points in exact original paragraph_text",
      "sentence_text_sha256": null,
      "entity_mentions": [],
      "relation_mentions": [],
      "adjudication_note": null
    }
  ],
  "adjudication": {"status": "not_started", "reviewer_ids": []}
}
```

Before use, finalize required entity/relation/evidence item schemas against Phase 7's validated
query-to-hop contract and Phase 6 source-span verification. Keep dataset paragraph flags separate
from the reviewer's span and graph annotations; retain disagreements and adjudication history.

## Release gate

Do not describe the pilot as a complete-witness evaluation until the query plans, source spans, and
graph assertion mappings have passed review. The 20-question sample is a smoke pilot only; it cannot
support statistical conclusions. This readiness work does not change Phase 8 answer acceptance or
authorize Phase 10.
