import re
from dataclasses import dataclass
from importlib import import_module
from typing import Protocol
from uuid import UUID

from app.db.vector_store import QdrantStore, VectorUnavailable, batches
from app.schemas.retrieval import IndexedChunk, RetrievalHit
from app.services.documents import normalize
from app.services.embeddings import EmbeddingService, EmbeddingUnavailable


@dataclass(frozen=True)
class RankedChunk:
    chunk: IndexedChunk
    score: float
    embedding_id: UUID | None = None


class Retriever(Protocol):
    def retrieve(self, query: str, top_k: int) -> list[RankedChunk]: ...


class DenseRetriever(Retriever, Protocol):
    pass


class SparseRetriever(Retriever, Protocol):
    pass


class QdrantDenseRetriever:
    def __init__(
        self,
        store: QdrantStore,
        encoder: EmbeddingService,
        chunks: list[IndexedChunk],
        threshold: float | None = None,
    ) -> None:
        self.store = store
        self.encoder = encoder
        self.chunks = chunks
        self.threshold = threshold

    def index(self) -> None:
        self.store.ensure_collection()
        for batch in batches(self.chunks):
            existing = self.store.existing(batch)
            missing = [
                chunk
                for chunk in batch
                if existing.get(self.store.point_id(chunk)) != self.store.payload(chunk)
            ]
            if missing:
                self.store.upsert(
                    missing, self.encoder.embed_documents([chunk.text for chunk in missing])
                )

    def retrieve(self, query: str, top_k: int) -> list[RankedChunk]:
        if not query.strip() or top_k < 1 or not self.chunks:
            return []
        self.index()
        canonical = {self.store.point_id(chunk): chunk for chunk in self.chunks}
        points = self.store.query(
            self.encoder.embed_query(normalize(query)),
            self.chunks[0].snapshot_revision,
            list(canonical),
            min(top_k, len(canonical)),
            self.threshold,
        )
        ranked = []
        for point in points:
            chunk = canonical.get(str(point["id"]))
            if chunk is None or point.get("payload") != self.store.payload(chunk):
                raise VectorUnavailable("Qdrant result does not match the canonical snapshot")
            ranked.append(RankedChunk(chunk, float(point["score"]), UUID(str(point["id"]))))
        return sorted(ranked, key=lambda item: (-item.score, str(item.chunk.chunk_id)))


def tokenize(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", normalize(text).casefold())


class BM25Retriever:
    def __init__(self, chunks: list[IndexedChunk], k1: float = 1.2, b: float = 0.75) -> None:
        self.chunks = sorted(chunks, key=lambda chunk: chunk.chunk_id)
        self.k1 = k1
        self.b = b

    def retrieve(self, query: str, top_k: int) -> list[RankedChunk]:
        terms = tokenize(query)
        if not terms or top_k < 1 or not self.chunks:
            return []
        tokens = [tokenize(chunk.text) for chunk in self.chunks]
        if not any(tokens):
            return []
        index = import_module("bm25s").BM25(method="lucene", k1=self.k1, b=self.b, backend="numpy")
        index.index(tokens, show_progress=False)
        scores = index.get_scores(terms)
        results = [
            RankedChunk(chunk, float(score))
            for chunk, score in zip(self.chunks, scores, strict=True)
            if score > 0
        ]
        return sorted(results, key=lambda item: (-item.score, item.chunk.chunk_id))[:top_k]


def hit(
    item: RankedChunk,
    method: str,
    rank: int,
    dense_score: float | None = None,
    sparse_score: float | None = None,
) -> RetrievalHit:
    span = item.chunk.sources[0]
    return RetrievalHit.model_validate(
        item.chunk.model_dump()
        | {
            "embedding_id": item.embedding_id,
            "source_span_id": span.source_span_id,
            "original_text": span.original_text,
            "page_number": span.page_number,
            "source_start_offset": span.source_start_offset,
            "source_end_offset": span.source_end_offset,
            "retrieval_method": method,
            "retrieval_score": item.score,
            "rank": rank,
            "dense_score": item.score if method == "dense" else dense_score,
            "sparse_score": item.score if method == "sparse" else sparse_score,
            "fused_score": item.score if method == "hybrid" else None,
            "metadata": {"heading": span.heading} if span.heading else {},
        }
    )


class Fusion(Protocol):
    def fuse(
        self, dense: list[RankedChunk], sparse: list[RankedChunk], top_k: int
    ) -> list[RetrievalHit]: ...


class ReciprocalRankFusion:
    def __init__(self, k: int = 60) -> None:
        if k < 0:
            raise ValueError("RRF smoothing must be nonnegative")
        self.k = k

    def fuse(
        self, dense: list[RankedChunk], sparse: list[RankedChunk], top_k: int
    ) -> list[RetrievalHit]:
        chunks: dict[tuple[UUID, UUID, UUID], IndexedChunk] = {}
        scores: dict[tuple, float] = {}
        embeddings: dict[tuple, UUID] = {}
        raw: list[dict[tuple, float]] = []
        for candidates in (dense, sparse):
            channel: dict[tuple, float] = {}
            for item in candidates:
                chunk = item.chunk
                key = (chunk.snapshot_revision, chunk.document_id, chunk.chunk_id)
                if key in channel:
                    continue
                if key in chunks and chunks[key] != chunk:
                    raise ValueError("Retrievers disagree on canonical chunk metadata")
                chunks[key] = chunk
                if item.embedding_id is not None:
                    embeddings[key] = item.embedding_id
                channel[key] = item.score
                scores[key] = scores.get(key, 0) + 1 / (self.k + len(channel))
            raw.append(channel)
        keys = sorted(scores, key=lambda key: (-scores[key], key))[: max(0, top_k)]
        return [
            hit(
                RankedChunk(chunks[key], scores[key], embeddings.get(key)),
                "hybrid",
                rank,
                raw[0].get(key),
                raw[1].get(key),
            )
            for rank, key in enumerate(keys, 1)
        ]


class HybridRetriever:
    def __init__(
        self, dense: DenseRetriever, sparse: SparseRetriever, fusion: Fusion, candidate_depth: int
    ) -> None:
        self.dense = dense
        self.sparse = sparse
        self.fusion = fusion
        self.candidate_depth = candidate_depth

    def retrieve(self, query: str, top_k: int) -> tuple[list[RetrievalHit], list[str]]:
        depth = max(self.candidate_depth, top_k)
        sparse = self.sparse.retrieve(query, depth)
        warnings = []
        try:
            dense = self.dense.retrieve(query, depth)
        except (VectorUnavailable, EmbeddingUnavailable):
            dense = []
            warnings.append("dense_unavailable")
        return self.fusion.fuse(dense, sparse, top_k), warnings
