from uuid import UUID

from app.core.retrieval_config import RetrievalSettings
from app.db.document_store import DocumentStore
from app.db.vector_store import QdrantStore, VectorUnavailable
from app.schemas.retrieval import RetrievalHit, SearchRequest
from app.services.embeddings import EmbeddingService
from app.services.retrievers import (
    BM25Retriever,
    HybridRetriever,
    QdrantDenseRetriever,
    RankedChunk,
    ReciprocalRankFusion,
    hit,
)


class UnknownSnapshot(ValueError):
    pass


class UnavailableDense:
    def retrieve(self, query: str, top_k: int) -> list[RankedChunk]:
        raise VectorUnavailable("Qdrant is not configured")


class RetrievalService:
    def __init__(
        self,
        documents: DocumentStore,
        vectors: QdrantStore | None,
        encoder: EmbeddingService,
        config: RetrievalSettings,
    ) -> None:
        self.documents = documents
        self.vectors = vectors
        self.encoder = encoder
        self.config = config

    def search(self, method: str, request: SearchRequest) -> tuple[list[RetrievalHit], list[str]]:
        if method == "sparse":
            return self._search(method, request)
        # Keep vector writes and pending deletion retries serialized.
        try:
            with self.documents.projection_lock():
                return self._search(method, request)
        except VectorUnavailable:
            if method != "hybrid":
                raise
            hits, _ = self._search("sparse", request)
            return [
                hit(
                    RankedChunk(row, 1 / (self.config.rrf_k + row.rank)),
                    "hybrid",
                    row.rank,
                    sparse_score=row.sparse_score,
                )
                for row in hits
            ], ["dense_unavailable"]

    def _search(self, method: str, request: SearchRequest) -> tuple[list[RetrievalHit], list[str]]:
        chunks = self.documents.active_chunks(request.snapshot_revision)
        if chunks is None:
            raise UnknownSnapshot("Unknown snapshot")
        if not chunks:
            return [], []
        sparse = BM25Retriever(chunks, self.config.bm25_k1, self.config.bm25_b)
        dense = (
            QdrantDenseRetriever(self.vectors, self.encoder, chunks, request.score_threshold)
            if self.vectors is not None
            else UnavailableDense()
        )
        if method == "hybrid":
            return HybridRetriever(
                dense, sparse, ReciprocalRankFusion(self.config.rrf_k), self.config.candidate_depth
            ).retrieve(request.query, request.top_k)
        ranked = (sparse if method == "sparse" else dense).retrieve(request.query, request.top_k)
        return [hit(row, method, rank) for rank, row in enumerate(ranked, 1)], []

    def delete(self, document: UUID) -> tuple[bool, bool]:
        if not self.documents.withdraw(document):
            return False, False
        if not self.documents.pending_cleanup(document):
            return True, True
        if self.vectors is None:
            return True, False
        try:
            with self.documents.projection_lock():
                self.vectors.delete_document(document)
                self.documents.finish_cleanup(document)
        except VectorUnavailable:
            return True, False
        return True, True
