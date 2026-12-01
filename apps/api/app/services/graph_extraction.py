import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

import regex  # type: ignore[import-untyped]


@dataclass(frozen=True)
class RawEntityMention:
    text: str
    start_char: int
    end_char: int
    entity_type: str
    confidence: float | None = None


@dataclass(frozen=True)
class RawRelation:
    subject_text: str
    subject_start: int
    subject_end: int
    predicate: str
    relation_type: str
    qualifiers: dict[str, str]
    object_text: str
    object_start: int
    object_end: int
    evidence_text: str
    evidence_start: int
    evidence_end: int
    confidence: float | None = None


class EntityExtractor(Protocol):
    name: str
    version: str
    config: dict[str, object]

    def extract(self, text: str) -> list[RawEntityMention]: ...


class RelationExtractor(Protocol):
    name: str
    version: str
    config: dict[str, object]

    def extract(self, text: str, mentions: Sequence[RawEntityMention]) -> list[RawRelation]: ...


class RegexEntityExtractor:
    """Deterministic candidate extractor; custom rules decide the entity labels."""

    name = "regex-entity-candidates"
    version = "1"

    def __init__(self, type_patterns: Mapping[str, str] | None = None) -> None:
        source_patterns = dict(type_patterns or {})
        self.type_patterns = {
            str(key).strip().upper(): regex.compile(value) for key, value in source_patterns.items()
        }
        self.config = {"type_patterns": source_patterns}
        self.default_pattern = regex.compile(
            r"(?<!\p{L})(?:\p{Lu}[\p{L}\p{M}\p{N}'’-]*"
            r"(?:\s+(?:of|the|and|&|\p{Lu}[\p{L}\p{M}\p{N}'’-]*)){0,4})"
        )

    def extract(self, text: str) -> list[RawEntityMention]:
        found: dict[tuple[int, int], RawEntityMention] = {}
        for kind, pattern in self.type_patterns.items():
            for match in pattern.finditer(text):
                if match.start() != match.end():
                    found[(match.start(), match.end())] = RawEntityMention(
                        match.group(), match.start(), match.end(), kind
                    )
        for match in self.default_pattern.finditer(text):
            key = (match.start(), match.end())
            found.setdefault(key, RawEntityMention(match.group(), *key, "OTHER"))
        return sorted(found.values(), key=lambda mention: (mention.start_char, mention.end_char))


@dataclass(frozen=True)
class RelationRule:
    predicate: str
    relation_type: str
    pattern: str
    qualifiers: Mapping[str, str] | None = None


class PatternRelationExtractor:
    """Extract only explicit configured subject–cue–object patterns."""

    name = "configured-relation-patterns"
    version = "1"

    def __init__(self, rules: Sequence[RelationRule] = ()) -> None:
        self.rules = tuple((rule, re.compile(rule.pattern, re.IGNORECASE)) for rule in rules)
        self.config = {
            "rules": [
                {
                    "predicate": rule.predicate,
                    "relation_type": rule.relation_type,
                    "pattern": rule.pattern,
                    "qualifiers": dict(rule.qualifiers or {}),
                }
                for rule in rules
            ]
        }

    def extract(self, text: str, mentions: Sequence[RawEntityMention]) -> list[RawRelation]:
        result: list[RawRelation] = []
        # A sentence boundary is required; a relation cannot bridge unrelated clauses.
        for sentence in re.finditer(r"[^.!?\n]+(?:[.!?]|$)", text):
            sentence_text = sentence.group().strip()
            trim = len(sentence.group()) - len(sentence.group().lstrip())
            sentence_start = sentence.start() + trim
            sentence_end = sentence_start + len(sentence_text)
            for rule, pattern in self.rules:
                for match in pattern.finditer(sentence_text):
                    subject_text = match.group("subject")
                    object_text = match.group("object")
                    subject_start = sentence_start + match.start("subject")
                    object_start = sentence_start + match.start("object")
                    subject_end = subject_start + len(subject_text)
                    object_end = object_start + len(object_text)
                    if not self._matches_mention(
                        subject_start, subject_end, subject_text, mentions
                    ) or not self._matches_mention(object_start, object_end, object_text, mentions):
                        continue
                    result.append(
                        RawRelation(
                            subject_text,
                            subject_start,
                            subject_end,
                            rule.predicate,
                            rule.relation_type,
                            dict(rule.qualifiers or {}),
                            object_text,
                            object_start,
                            object_end,
                            sentence_text,
                            sentence_start,
                            sentence_end,
                        )
                    )
        return result

    @staticmethod
    def _matches_mention(
        start: int, end: int, text: str, mentions: Sequence[RawEntityMention]
    ) -> bool:
        return any(
            mention.start_char == start and mention.end_char == end and mention.text == text
            for mention in mentions
        )
