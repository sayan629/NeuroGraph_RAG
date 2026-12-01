from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.graph import (
    EntityMention,
    GraphBuildJob,
    GraphBuildStatus,
    GraphRelation,
    RelationEvidence,
)
from app.services.chunking import ChunkingConfig, chunk_document
from app.services.documents import extract_document, mapped_normalization
from app.services.entity_resolution import EntityResolver, normalize_entity_name
from app.services.graph import GraphBuildService
from app.services.graph_extraction import (
    PatternRelationExtractor,
    RegexEntityExtractor,
    RelationRule,
)


def test_graph_contracts_keep_normalized_and_original_offsets() -> None:
    snapshot, document, chunk, entity = uuid4(), uuid4(), uuid4(), uuid4()
    mention = EntityMention(
        mention_id=uuid4(),
        entity_id=entity,
        snapshot_revision=snapshot,
        document_id=document,
        chunk_id=chunk,
        source_span_id=uuid4(),
        start_char=0,
        end_char=1,
        original_start_offset=4,
        original_end_offset=6,
        exact_text="e\u0301",
        normalized_text="é",
        entity_type="OTHER",
        extractor_metadata={"name": "fixture"},
    )
    assert mention.exact_text != mention.normalized_text
    with pytest.raises(ValidationError):
        EntityMention.model_validate(mention.model_dump() | {"original_end_offset": 5})


def test_relation_requires_evidence_and_preserves_conflicting_qualifiers() -> None:
    snapshot, relation_id, doc, chunk = uuid4(), uuid4(), uuid4(), uuid4()
    evidence = RelationEvidence(
        evidence_id=uuid4(),
        assertion_id=relation_id,
        snapshot_revision=snapshot,
        document_id=doc,
        chunk_id=chunk,
        source_span_id=uuid4(),
        start_char=0,
        end_char=17,
        original_start_offset=0,
        original_end_offset=17,
        exact_text="A founded B today",
        extractor_metadata={"rule": "explicit"},
    )
    base = dict(
        assertion_id=relation_id,
        snapshot_revision=snapshot,
        subject_entity_id=uuid4(),
        predicate="founded",
        object_entity_id=uuid4(),
        relation_type="FOUNDED",
        evidence=[evidence],
    )
    positive = GraphRelation(**base, qualifiers={"polarity": "positive"})
    negative_assertion_id = uuid4()
    negative = GraphRelation(
        **(
            base
            | {
                "assertion_id": negative_assertion_id,
                "qualifiers": {"polarity": "negative"},
                "evidence": [evidence.model_copy(update={"assertion_id": negative_assertion_id})],
            }
        )
    )
    assert positive.qualifiers != negative.qualifiers
    with pytest.raises(ValidationError):
        GraphRelation(**(base | {"evidence": []}))


def test_successful_build_contract_requires_all_chunks_completed() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValidationError):
        GraphBuildJob(
            job_id=uuid4(),
            snapshot_revision=uuid4(),
            status=GraphBuildStatus.SUCCEEDED,
            graph_schema_version="graph-v1",
            extractor_name="rules",
            extractor_version="1",
            total_chunks=2,
            completed_chunks=1,
            created_at=now,
            updated_at=now,
        )


def test_entity_normalization_and_resolution_are_deterministic_and_snapshot_scoped() -> None:
    resolver = EntityResolver()
    snapshot_a, snapshot_b = uuid4(), uuid4()
    first = resolver.resolve("corpus", snapshot_a, "  Émile   Zola ", "person")
    repeated = resolver.resolve("corpus", snapshot_a, "Émile Zola", "PERSON")
    other_snapshot = resolver.resolve("corpus", snapshot_b, "Émile Zola", "PERSON")
    assert normalize_entity_name("Émile   Zola") == "émile zola"
    assert first.entity_id == repeated.entity_id
    assert first.entity_id != other_snapshot.entity_id
    assert first.method == "exact-normalized-name-type"


def test_regex_entity_extraction_and_explicit_relation_patterns() -> None:
    text = "Alice Smith founded Acme Labs. Alice also met Bob."
    entities = RegexEntityExtractor().extract(text)
    assert [mention.text for mention in entities] == ["Alice Smith", "Acme Labs", "Alice", "Bob"]
    extractor = PatternRelationExtractor(
        [
            RelationRule(
                predicate="founded",
                relation_type="FOUNDED",
                pattern=r"(?P<subject>Alice Smith) founded (?P<object>Acme Labs)",
                qualifiers={"polarity": "positive"},
            )
        ]
    )
    relations = extractor.extract(text, entities)
    assert len(relations) == 1
    assert relations[0].evidence_text == "Alice Smith founded Acme Labs."
    assert relations[0].qualifiers == {"polarity": "positive"}
    assert PatternRelationExtractor().extract(text, entities) == []


def test_original_span_mapping_handles_unicode_and_exact_text() -> None:
    original = "Cafe\u0301 says 😀 arrived."
    document = extract_document("unicode.txt", original.encode(), 1000)
    snapshot, document_id = uuid4(), uuid4()
    chunk = chunk_document(
        document,
        snapshot,
        document_id,
        ChunkingConfig(size=100, minimum=10, maximum=100, overlap=0, mode="fixed"),
    )[0]
    _, mapping = mapped_normalization(original)
    start = chunk.text.index("😀")
    raw_start, raw_end, exact = GraphBuildService._original_span(
        chunk, start, start + 1, mapping, original
    )
    assert exact == "😀"
    assert original[raw_start:raw_end] == exact
    assert chunk.text[start : start + 1] == "😀"


@pytest.mark.parametrize("confidence", [-0.1, 1.1, float("nan")])
def test_extractor_confidence_must_be_finite_and_bounded(confidence: float) -> None:
    with pytest.raises(ValueError):
        GraphBuildService._validate_confidence(confidence)
