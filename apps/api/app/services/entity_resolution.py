import unicodedata
from dataclasses import dataclass
from uuid import UUID

from app.services.documents import stable_id


def normalize_entity_name(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).split()).casefold()


@dataclass(frozen=True)
class ResolutionDecision:
    entity_id: UUID
    canonical_name: str
    normalized_name: str
    entity_type: str
    method: str
    scope: str


class EntityResolver:
    """Conservative exact-key resolver; fuzzy and cross-snapshot merging are disabled."""

    method = "exact-normalized-name-type"
    version = "1"

    def resolve(
        self, corpus_id: str, snapshot_revision: UUID, canonical_name: str, entity_type: str
    ) -> ResolutionDecision:
        canonical = " ".join(canonical_name.split())
        normalized = normalize_entity_name(canonical)
        kind = entity_type.strip().upper() or "OTHER"
        if not normalized:
            raise ValueError("Entity name normalizes to an empty string")
        identifier = stable_id("graph-entity", corpus_id, snapshot_revision, normalized, kind)
        return ResolutionDecision(
            entity_id=identifier,
            canonical_name=canonical,
            normalized_name=normalized,
            entity_type=kind,
            method=self.method,
            scope=str(snapshot_revision),
        )
