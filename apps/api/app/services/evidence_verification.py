import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.schemas.verification import (
    EvidenceSupportAssessment,
    SupportKind,
    VerificationClassification,
)


@dataclass(frozen=True)
class RelationClaim:
    assertion_id: UUID
    snapshot_revision: UUID
    subject: str
    subject_aliases: tuple[str, ...]
    predicate: str
    object: str
    object_aliases: tuple[str, ...]
    qualifiers: dict[str, str]


class EvidenceVerifier(Protocol):
    name: str
    version: str
    configuration_version: str

    def verify(
        self, claim: RelationClaim, source_text: str, surrounding_context: str | None = None
    ) -> EvidenceSupportAssessment: ...


def _normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def _occurrences(text: str, terms: Sequence[str]) -> list[tuple[int, int]]:
    hits: set[tuple[int, int]] = set()
    for term in terms:
        candidate = _normalize(term)
        if not candidate:
            continue
        pattern = re.compile(rf"(?<!\w){re.escape(candidate)}(?!\w)", re.UNICODE)
        hits.update((match.start(), match.end()) for match in pattern.finditer(text))
    return sorted(hits)


def _predicate_variants(predicate: str) -> tuple[str, ...]:
    cue = _normalize(predicate.replace("_", " ").replace("-", " "))
    variants = {cue}
    if cue.endswith("ied") and len(cue) > 3:
        variants.add(cue[:-3] + "y")
    elif cue.endswith("ed") and len(cue) > 3:
        variants.add(cue[:-2])
        variants.add(cue[:-1])
    elif cue.endswith("s") and len(cue) > 2:
        variants.add(cue[:-1])
    elif cue.endswith("ing") and len(cue) > 4:
        variants.add(cue[:-3])
    return tuple(sorted(term for term in variants if term))


class DeterministicLexicalVerifier:
    """Conservative explicit-cue baseline; it is not an entailment model."""

    name = "deterministic-lexical"
    version = "1"
    configuration_version = "lexical-v1"
    _negations = re.compile(r"\b(?:not|never|no|without|denied|deny|fails? to)\b", re.UNICODE)

    def verify(
        self,
        claim: RelationClaim,
        source_text: str,
        surrounding_context: str | None = None,
    ) -> EvidenceSupportAssessment:
        del surrounding_context
        text = _normalize(source_text)
        subject_terms = (claim.subject, *claim.subject_aliases)
        object_terms = (claim.object, *claim.object_aliases)
        subject_hits = _occurrences(text, subject_terms)
        object_hits = _occurrences(text, object_terms)
        if not subject_hits or not object_hits:
            return EvidenceSupportAssessment(
                classification=VerificationClassification.INSUFFICIENT,
                support_kind=SupportKind.MISSING_RELATION_CUE,
                explanation="The exact source span does not contain both relation endpoints.",
            )

        cue_hits = _occurrences(text, _predicate_variants(claim.predicate))
        if not cue_hits:
            return EvidenceSupportAssessment(
                classification=VerificationClassification.INSUFFICIENT,
                support_kind=SupportKind.CO_OCCURRENCE,
                explanation=(
                    "Both entities occur, but the source span has no matching relation cue."
                ),
            )

        direct: list[tuple[tuple[int, int], tuple[int, int], tuple[int, int], bool]] = []
        reverse_passive = re.compile(r"\b(?:by|from)\b", re.UNICODE)
        for subject in subject_hits:
            for obj in object_hits:
                if subject[1] <= obj[0]:
                    for cue_start, cue_end in cue_hits:
                        if subject[1] <= cue_start and cue_end <= obj[0]:
                            local = text[max(subject[1], cue_start - 48) : cue_start]
                            direct.append(
                                (
                                    subject,
                                    obj,
                                    (cue_start, cue_end),
                                    bool(self._negations.search(local)),
                                )
                            )
                elif obj[1] <= subject[0]:
                    for cue_start, cue_end in cue_hits:
                        if obj[1] <= cue_start and cue_end <= subject[0]:
                            tail = text[cue_end : subject[0]]
                            if reverse_passive.search(tail):
                                local = text[max(obj[1], cue_start - 48) : cue_start]
                                direct.append(
                                    (
                                        subject,
                                        obj,
                                        (cue_start, cue_end),
                                        bool(self._negations.search(local)),
                                    )
                                )
        if not direct:
            return EvidenceSupportAssessment(
                classification=VerificationClassification.UNCERTAIN,
                support_kind=SupportKind.AMBIGUOUS,
                explanation=(
                    "The relation cue and endpoints occur, but the span does not establish their "
                    "direction in the configured baseline."
                ),
            )

        observed_negative = any(item[3] for item in direct)
        expected_polarity = _normalize(claim.qualifiers.get("polarity", "positive"))
        expected_negative = expected_polarity in {"negative", "negated", "false"}
        if observed_negative != expected_negative:
            return EvidenceSupportAssessment(
                classification=VerificationClassification.CONTRADICTED,
                support_kind=SupportKind.CONTRADICTORY,
                explanation=(
                    "The explicit relation cue has polarity opposite to the graph assertion."
                ),
            )

        temporal = {
            key: value
            for key, value in claim.qualifiers.items()
            if key.casefold() in {"year", "date", "time", "temporal", "valid_from", "start_date"}
        }
        for value in temporal.values():
            normalized_value = _normalize(value)
            if normalized_value and normalized_value not in text:
                years = re.findall(r"\b(?:1[0-9]{3}|20[0-9]{2})\b", text)
                expected_year = re.search(r"\b(?:1[0-9]{3}|20[0-9]{2})\b", normalized_value)
                if years and expected_year and expected_year.group() not in years:
                    return EvidenceSupportAssessment(
                        classification=VerificationClassification.CONTRADICTED,
                        support_kind=SupportKind.CONTRADICTORY,
                        explanation="The explicit relation is associated with a different year.",
                    )
                return EvidenceSupportAssessment(
                    classification=VerificationClassification.UNCERTAIN,
                    support_kind=SupportKind.AMBIGUOUS,
                    explanation=(
                        "The source span does not resolve the assertion's temporal qualifier."
                    ),
                )

        return EvidenceSupportAssessment(
            classification=VerificationClassification.SUPPORTED,
            support_kind=SupportKind.DIRECT,
            explanation=(
                "The source span contains the configured endpoints and explicit relation cue."
            ),
        )
