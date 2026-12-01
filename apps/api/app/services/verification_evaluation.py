import time
from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil
from pathlib import Path

from app.schemas.verification import VerificationClassification
from app.schemas.verification_evaluation import VerificationEvaluationExample
from app.services.evidence_verification import EvidenceVerifier, RelationClaim

CLASSIFIABLE_LABELS = (
    VerificationClassification.SUPPORTED.value,
    VerificationClassification.CONTRADICTED.value,
    VerificationClassification.INSUFFICIENT.value,
    VerificationClassification.UNCERTAIN.value,
)


@dataclass(frozen=True)
class ClassificationEvaluation:
    count: int
    accuracy: float | None
    precision: dict[str, float | None]
    recall: dict[str, float | None]
    f1: dict[str, float | None]
    macro_f1: float | None
    confusion_matrix: dict[str, dict[str, int]]
    contradiction_precision: float | None
    contradiction_recall: float | None
    uncertainty_precision: float | None
    uncertainty_recall: float | None


@dataclass(frozen=True)
class CalibrationEvaluation:
    count: int
    brier_score: float | None
    expected_calibration_error: float | None


@dataclass(frozen=True)
class OperationalEvaluation:
    count: int
    source_span_validity_rate: float | None
    mean_latency_ms: float | None
    p50_latency_ms: float | None
    p95_latency_ms: float | None
    measured_cost: float | None


@dataclass(frozen=True)
class VerificationEvaluationSummary:
    classification: ClassificationEvaluation
    operational: OperationalEvaluation


def load_annotations_jsonl(path: Path) -> list[VerificationEvaluationExample]:
    examples = []
    seen: set[str] = set()
    with path.open(encoding="utf-8") as annotation_file:
        for line_number, line in enumerate(annotation_file, start=1):
            if not line.strip():
                continue
            try:
                example = VerificationEvaluationExample.model_validate_json(line)
            except ValueError as exc:
                raise ValueError(f"Invalid annotation at line {line_number}") from exc
            if example.example_id in seen:
                raise ValueError(f"Duplicate example_id at line {line_number}")
            seen.add(example.example_id)
            examples.append(example)
    return examples


def evaluate_annotations(
    examples: Sequence[VerificationEvaluationExample],
    verifier: EvidenceVerifier,
    *,
    split: str = "test",
) -> VerificationEvaluationSummary:
    selected = [item for item in examples if item.split == split]
    eligible = [item for item in selected if item.source_span_valid]
    gold: list[str] = []
    predicted: list[str] = []
    latency_ms: list[int] = []
    for item in eligible:
        claim = RelationClaim(
            assertion_id=item.assertion_id,
            snapshot_revision=item.snapshot_revision,
            subject=item.subject,
            subject_aliases=tuple(item.subject_aliases),
            predicate=item.predicate,
            object=item.object,
            object_aliases=tuple(item.object_aliases),
            qualifiers=item.qualifiers,
        )
        started = time.perf_counter()
        assessment = verifier.verify(claim, item.exact_source_text)
        latency_ms.append(max(0, int((time.perf_counter() - started) * 1000)))
        gold.append(item.gold_class)
        if assessment.classification.value not in CLASSIFIABLE_LABELS:
            raise ValueError("Verifier output is not a classifiable evidence label")
        predicted.append(assessment.classification.value)
    classification = evaluate_classification(gold, predicted)
    operational = evaluate_operational(
        source_span_valid=[item.source_span_valid for item in selected],
        latency_ms=latency_ms,
    )
    return VerificationEvaluationSummary(classification, operational)


def evaluate_classification(
    gold: Sequence[str], predicted: Sequence[str]
) -> ClassificationEvaluation:
    if len(gold) != len(predicted):
        raise ValueError("Gold and predicted label arrays must have equal length")
    if any(label not in CLASSIFIABLE_LABELS for label in (*gold, *predicted)):
        raise ValueError("Classification metrics require the four adjudicated support labels")
    labels = CLASSIFIABLE_LABELS
    matrix = {actual: {guess: 0 for guess in labels} for actual in labels}
    for actual, guess in zip(gold, predicted, strict=True):
        matrix[actual][guess] += 1
    total = len(gold)
    precision: dict[str, float | None] = {}
    recall: dict[str, float | None] = {}
    f1: dict[str, float | None] = {}
    for label in labels:
        true_positive = matrix[label][label]
        predicted_count = sum(matrix[actual][label] for actual in labels)
        gold_count = sum(matrix[label].values())
        p = true_positive / predicted_count if predicted_count else None
        r = true_positive / gold_count if gold_count else None
        precision[label], recall[label] = p, r
        f1[label] = (
            2 * p * r / (p + r)
            if p is not None and r is not None and p + r
            else 0.0
            if p is not None or r is not None
            else None
        )
    defined_f1 = [value for value in f1.values() if value is not None]
    correct = sum(matrix[label][label] for label in labels)
    contradiction = VerificationClassification.CONTRADICTED.value
    uncertain = VerificationClassification.UNCERTAIN.value
    return ClassificationEvaluation(
        count=total,
        accuracy=correct / total if total else None,
        precision=precision,
        recall=recall,
        f1=f1,
        macro_f1=sum(defined_f1) / len(defined_f1) if defined_f1 else None,
        confusion_matrix=matrix,
        contradiction_precision=precision[contradiction],
        contradiction_recall=recall[contradiction],
        uncertainty_precision=precision[uncertain],
        uncertainty_recall=recall[uncertain],
    )


def evaluate_calibration(
    scores: Sequence[float | None], binary_targets: Sequence[int], *, bins: int = 10
) -> CalibrationEvaluation:
    if len(scores) != len(binary_targets):
        raise ValueError("Score and target arrays must have equal length")
    if bins < 1 or any(target not in (0, 1) for target in binary_targets):
        raise ValueError("Use binary targets and a positive calibration bin count")
    if any(score is not None and not 0 <= score <= 1 for score in scores):
        raise ValueError("Calibration scores must be between zero and one")
    pairs = [
        (score, target)
        for score, target in zip(scores, binary_targets, strict=True)
        if score is not None
    ]
    if len(pairs) != len(scores) or not pairs:
        return CalibrationEvaluation(len(pairs), None, None)
    brier = sum((score - target) ** 2 for score, target in pairs) / len(pairs)
    buckets: dict[int, list[tuple[float, int]]] = {index: [] for index in range(bins)}
    for score, target in pairs:
        buckets[min(int(score * bins), bins - 1)].append((score, target))
    ece = sum(
        len(values)
        / len(pairs)
        * abs(
            sum(score for score, _ in values) / len(values)
            - sum(target for _, target in values) / len(values)
        )
        for values in buckets.values()
        if values
    )
    return CalibrationEvaluation(len(pairs), brier, ece)


def evaluate_operational(
    *,
    source_span_valid: Sequence[bool],
    latency_ms: Sequence[int],
    measured_costs: Sequence[float | None] | None = None,
) -> OperationalEvaluation:
    if any(value < 0 for value in latency_ms):
        raise ValueError("Latency values must be nonnegative")
    if measured_costs is not None and len(measured_costs) != len(latency_ms):
        raise ValueError("Cost and latency arrays must have equal length")
    if measured_costs is not None and any(
        value is not None and value < 0 for value in measured_costs
    ):
        raise ValueError("Measured costs must be nonnegative")
    ordered = sorted(latency_ms)
    count = len(ordered)

    def percentile(value: float) -> float | None:
        if not ordered:
            return None
        index = max(0, ceil(count * value) - 1)
        return float(ordered[index])

    observed_costs = list(measured_costs or [])
    measured_cost = (
        sum(value for value in observed_costs if value is not None)
        if observed_costs and all(value is not None for value in observed_costs)
        else None
    )
    return OperationalEvaluation(
        count=count,
        source_span_validity_rate=(
            sum(source_span_valid) / len(source_span_valid) if source_span_valid else None
        ),
        mean_latency_ms=sum(ordered) / count if count else None,
        p50_latency_ms=percentile(0.50),
        p95_latency_ms=percentile(0.95),
        measured_cost=measured_cost,
    )
