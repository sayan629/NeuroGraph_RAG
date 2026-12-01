from datetime import UTC, datetime
from uuid import uuid4

from app.core.agra_config import AGRASettings
from app.schemas.agra import (
    AGRABudgetLimits,
    AGRAEvidenceReference,
    AGRAExecutionRequest,
    AGRARetrievalChannel,
)
from app.schemas.contracts import SourceSpan
from app.schemas.retrieval import IndexedChunk, OriginalSource, RetrievalHit
from app.services.agra_controller import AGRAControllerService


class FakeDocuments:
    def __init__(self, chunk):
        self.chunk = chunk

    def active_chunks(self, snapshot):
        return [self.chunk] if snapshot == self.chunk.snapshot_revision else None


class OriginalRetrieval:
    def __init__(self, chunk, hit):
        self.documents = FakeDocuments(chunk)
        self.hit = hit

    def search(self, method, request):
        return [self.hit], []


class ReplayOnlyRetrieval:
    def __init__(self, chunk):
        self.documents = FakeDocuments(chunk)

    def search(self, method, request):
        raise AssertionError("Replay must use recorded observations, not live retrieval")


class NoGraph:
    def list_entities(self, **kwargs):
        return []

    def traverse(self, *args, **kwargs):
        raise AssertionError("No graph traversal expected")


def test_replay_rehydrates_exact_canonical_source_span_from_snapshot_chunk():
    snapshot, document, chunk_id, span_id, group = (uuid4() for _ in range(5))
    chunk = IndexedChunk(
        chunk_id=chunk_id,
        snapshot_revision=snapshot,
        document_id=document,
        document_version_id=uuid4(),
        chunk_index=0,
        text="Alice knows Bob",
        document_start=0,
        document_end=15,
        text_sha256="a" * 64,
        source_group=group,
        sources=[
            OriginalSource(
                source_span_id=span_id,
                pointer=SourceSpan(
                    snapshot_revision=str(snapshot),
                    document_id=str(document),
                    chunk_id=str(chunk_id),
                    start_char=0,
                    end_char=5,
                ),
                original_text="Alice",
                source_start_offset=0,
                source_end_offset=5,
            )
        ],
        created_at=datetime.now(UTC),
    )
    reference = AGRAEvidenceReference(
        snapshot_revision=snapshot,
        document_id=document,
        chunk_id=chunk_id,
        source_span_id=span_id,
        start_char=0,
        end_char=5,
        original_start_offset=0,
        original_end_offset=5,
        source_group=group,
        retrieval_channel=AGRARetrievalChannel.SPARSE,
        retrieval_rank=2,
        retrieval_score=0.75,
    )

    hits = AGRAControllerService._rebuild_retrieval_hits([chunk], [reference])

    assert len(hits) == 1
    assert hits[0].chunk_id == chunk_id
    assert hits[0].source_span_id == span_id
    assert hits[0].original_text == "Alice"
    assert hits[0].rank == 2
    assert hits[0].retrieval_method == "sparse"
    assert hits[0].retrieval_score == 0.75


def test_replay_drops_span_when_canonical_offsets_do_not_match_snapshot():
    snapshot, document, chunk_id, span_id = (uuid4() for _ in range(4))
    chunk = IndexedChunk(
        chunk_id=chunk_id,
        snapshot_revision=snapshot,
        document_id=document,
        document_version_id=uuid4(),
        chunk_index=0,
        text="Alice knows Bob",
        document_start=0,
        document_end=15,
        text_sha256="b" * 64,
        source_group=uuid4(),
        sources=[
            OriginalSource(
                source_span_id=span_id,
                pointer=SourceSpan(
                    snapshot_revision=str(snapshot),
                    document_id=str(document),
                    chunk_id=str(chunk_id),
                    start_char=0,
                    end_char=5,
                ),
                original_text="Alice",
                source_start_offset=0,
                source_end_offset=5,
            )
        ],
        created_at=datetime.now(UTC),
    )
    reference = AGRAEvidenceReference(
        snapshot_revision=snapshot,
        document_id=document,
        chunk_id=chunk_id,
        source_span_id=span_id,
        start_char=0,
        end_char=6,
        original_start_offset=0,
        original_end_offset=5,
        retrieval_channel=AGRARetrievalChannel.SPARSE,
    )

    assert AGRAControllerService._rebuild_retrieval_hits([chunk], [reference]) == []


def test_controller_replays_recorded_candidates_without_live_retrieval():
    snapshot, document, chunk_id, span_id, group = (uuid4() for _ in range(5))
    chunk = IndexedChunk(
        chunk_id=chunk_id,
        snapshot_revision=snapshot,
        document_id=document,
        document_version_id=uuid4(),
        chunk_index=0,
        text="Alice knows Bob",
        document_start=0,
        document_end=15,
        text_sha256="c" * 64,
        source_group=group,
        sources=[
            OriginalSource(
                source_span_id=span_id,
                pointer=SourceSpan(
                    snapshot_revision=str(snapshot),
                    document_id=str(document),
                    chunk_id=str(chunk_id),
                    start_char=0,
                    end_char=5,
                ),
                original_text="Alice",
                source_start_offset=0,
                source_end_offset=5,
            )
        ],
        created_at=datetime.now(UTC),
    )
    hit = RetrievalHit(
        **chunk.model_dump(),
        source_span_id=span_id,
        original_text="Alice",
        page_number=None,
        source_start_offset=0,
        source_end_offset=5,
        retrieval_score=0.8,
        retrieval_method="hybrid",
        rank=1,
        metadata={},
    )
    budget = AGRABudgetLimits(
        max_iterations=1,
        max_dense_calls=1,
        max_sparse_calls=1,
        max_hybrid_calls=1,
        max_graph_expansions=0,
        max_verification_calls=0,
    )
    request = AGRAExecutionRequest(
        query="What happened?", snapshot_revision=snapshot, budget=budget
    )
    settings = AGRASettings()
    original_service = AGRAControllerService(
        settings=settings,
        retrieval=OriginalRetrieval(chunk, hit),
        graph=NoGraph(),
        verification=None,
    )
    original_response, original_trace = original_service.run(request)

    replay_service = AGRAControllerService(
        settings=settings,
        retrieval=ReplayOnlyRetrieval(chunk),
        graph=NoGraph(),
        verification=None,
    )
    replay_response, replay_trace = replay_service.run(request, original_trace)

    assert original_response.decision.value == "ABSTAIN"
    assert replay_response.decision.value == "ABSTAIN"
    original_candidates = original_trace.actions[0].output_evidence
    replay_candidates = replay_trace.actions[0].output_evidence
    assert [item.source_span_id for item in replay_candidates] == [
        item.source_span_id for item in original_candidates
    ]
    assert replay_trace.actions[0].status.value == "succeeded"
