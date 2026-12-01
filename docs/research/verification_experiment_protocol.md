# Source-span verification experiment protocol

## Research target

This protocol evaluates the existing Phase 1 question: whether checking graph relations against original source spans improves evidence quality and provides more reliable inputs for adaptive retrieval decisions. It does not change the hypotheses, implement the adaptive controller, or claim experimental results.

## Annotation unit and JSONL fields

The annotation unit is one relation assertion paired with one exact evidence span. Keep examples in JSONL. Each line follows `apps/api/app/schemas/verification_evaluation.py` and contains:

- stable `example_id`, split (`train`, `development`, `test`), and Phase 4 `source_group`;
- assertion, snapshot, document, chunk, deterministic span-alias IDs, normalized chunk offsets, and original extracted-text offsets;
- canonical subject, predicate, object, aliases, qualifiers, and exact original source text;
- independently adjudicated `source_span_valid`, `gold_class`, and `support_kind`;
- annotator IDs, adjudication flag, and optional note.

Use `SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT`, or `UNCERTAIN` labels. Record `SOURCE_UNAVAILABLE` cases in the separate resolver track rather than using them as relation-classification negatives. Keep direct support distinct from indirect inference; label co-occurrence-only cases as insufficient and preserve contradictory alternatives.

`research/experiments/verification_annotations.template.jsonl` is a fill-in template, not a labeled example or benchmark result. The reproducible settings skeleton is `research/experiments/verification.example.toml`.

## Review and sampling

Two annotators should label support direction, contradiction, ambiguity, source validity, time, polarity, and scope independently; adjudicate disagreements and retain both original labels. Stratify examples by predicate, relation direction, source type, evidence length, temporal qualifiers, negation, co-occurrence-only negatives, Unicode normalization, and source status. Group train/development/test partitions by source group and snapshot to limit duplicate leakage. Freeze split and verifier configuration before reporting test results.

## Evaluation tracks and metrics

1. **Source-span resolution:** tuple/offset/excerpt validity rate; valid, invalid, stale, cross-snapshot, unpublished, and withdrawn cases are reported separately.
2. **Passage classification:** confusion matrix, accuracy, per-class precision/recall/F1, macro-F1, contradiction precision/recall, and uncertainty precision/recall.
3. **Relation assessment:** compare mixed/support/contradiction/insufficient/uncertain outcomes with relation-level adjudications; measure whether minority contradictions and provenance defects remain visible.
4. **Operations:** verifier latency and measurable cost. Cost is null unless a measured rate or provider price is supplied.
5. **Calibration:** Brier score, expected calibration error, and reliability bins only when the verifier emits scores and a probability target has been defined and labeled. The Phase 6 deterministic baseline emits no score, so calibration metrics are unavailable for it.

The core evaluation helpers are in `apps/api/app/services/verification_evaluation.py`. They accept manually labeled JSONL data and exclude invalid source spans from relation-classification metrics while reporting source validity separately. Test-set results must not be used to tune predicates, thresholds, or verifier configurations.

## Dataset mapping

MuSiQue, 2WikiMultiHopQA, and HotpotQA do not automatically supply exact graph assertion-to-span support, contradiction, uncertainty, or withdrawal labels. Using them for this experiment requires additional relation extraction review and span-level annotation, including direction, polarity, temporal scope, and co-occurrence negatives. Native answer/evidence labels may be reused only after a documented mapping audit. No synthetic benchmark results are reported by this repository.

## Reproducibility record

Record corpus and snapshot IDs; annotation revision and grouped splits; extraction configuration; verifier name/version; configuration digest; runtime/Python versions; exact evaluation command; latency measurement setup; optional cost rate; and metric code revision. Preserve raw adjudications and run IDs. The verifier's heuristic class labels are not factual ground truth, and no Phase 6 metric establishes scientific improvement.
