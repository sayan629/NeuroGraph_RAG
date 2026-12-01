import json
from collections.abc import Iterator
from typing import Any
from uuid import UUID

import httpx

from app.schemas.retrieval import IndexedChunk
from app.services.documents import digest, stable_id
from app.services.embeddings import EmbeddingConfig, validate_vectors

COLLECTION_PREFIX = "neurograph_chunks_"


class VectorUnavailable(RuntimeError):
    pass


def batches[T](items: list[T], size: int = 128) -> Iterator[list[T]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


class QdrantStore:
    def __init__(self, client: httpx.Client, config: EmbeddingConfig) -> None:
        self.client = client
        self.config = config
        identity = json.dumps(config.identity(), sort_keys=True)
        self.collection = COLLECTION_PREFIX + digest(identity)
        self.path = f"/collections/{self.collection}"

    def _call(
        self, method: str, path: str, *, body: dict | None = None, missing: bool = False
    ) -> Any:
        try:
            response = self.client.request(method, path, json=body)
            if missing and response.status_code == 404:
                return None
            response.raise_for_status()
            payload = response.json()
            if payload.get("status") != "ok":
                raise ValueError("Qdrant request did not complete")
            return payload["result"]
        except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError) as exc:
            raise VectorUnavailable("Qdrant operation failed") from exc

    def ensure_collection(self) -> None:
        info = self._call("GET", self.path, missing=True)
        if info is None:
            try:
                self._call(
                    "PUT",
                    self.path,
                    body={
                        "vectors": {"size": self.config.dimension, "distance": "Cosine"},
                        "metadata": self.config.identity(),
                    },
                )
            except VectorUnavailable:
                if self._call("GET", self.path, missing=True) is None:
                    raise
            info = self._call("GET", self.path)
        params = info["config"]["params"]["vectors"]
        if (
            params.get("size") != self.config.dimension
            or params.get("distance", "").lower() != "cosine"
        ):
            raise VectorUnavailable("Qdrant collection vector configuration conflicts with encoder")
        if info["config"].get("metadata") != self.config.identity():
            raise VectorUnavailable("Qdrant collection metadata conflicts with encoder")

    def point_id(self, chunk: IndexedChunk) -> str:
        return str(
            stable_id(
                "embedding",
                self.collection,
                chunk.snapshot_revision,
                chunk.document_id,
                chunk.chunk_id,
            )
        )

    def payload(self, chunk: IndexedChunk) -> dict:
        return {
            "snapshot_revision": str(chunk.snapshot_revision),
            "document_id": str(chunk.document_id),
            "document_version_id": str(chunk.document_version_id),
            "chunk_id": str(chunk.chunk_id),
            "source_group": str(chunk.source_group),
            "text_sha256": chunk.text_sha256,
            "source_spans": [item.pointer.model_dump() for item in chunk.sources],
        }

    def existing(self, chunks: list[IndexedChunk]) -> dict[str, dict]:
        result = self._call(
            "POST",
            f"{self.path}/points",
            body={
                "ids": [self.point_id(chunk) for chunk in chunks],
                "with_payload": True,
                "with_vector": False,
            },
        )
        return {str(point["id"]): point["payload"] for point in result}

    def upsert(self, chunks: list[IndexedChunk], vectors: list[list[float]]) -> None:
        validate_vectors(vectors, len(chunks), self.config.dimension)
        self._call(
            "PUT",
            f"{self.path}/points?wait=true",
            body={
                "points": [
                    {"id": self.point_id(chunk), "vector": vector, "payload": self.payload(chunk)}
                    for chunk, vector in zip(chunks, vectors, strict=True)
                ],
            },
        )

    def query(
        self,
        vector: list[float],
        snapshot: UUID,
        point_ids: list[str],
        limit: int,
        threshold: float | None,
    ) -> list[dict]:
        validate_vectors([vector], 1, self.config.dimension)
        body: dict = {
            "query": vector,
            "limit": limit,
            "with_payload": True,
            "params": {"exact": True},
            "filter": {
                "must": [
                    {"key": "snapshot_revision", "match": {"value": str(snapshot)}},
                    {"has_id": point_ids},
                ]
            },
        }
        if threshold is not None:
            body["score_threshold"] = threshold
        points = self._call("POST", f"{self.path}/points/query", body=body, missing=True)
        return [] if points is None else list(points["points"])

    def delete_document(self, document_id: UUID) -> None:
        collections = self._call("GET", "/collections")["collections"]
        for record in collections:
            name = record["name"]
            if name.startswith(COLLECTION_PREFIX):
                self._call(
                    "POST",
                    f"/collections/{name}/points/delete?wait=true",
                    body={
                        "filter": {
                            "must": [
                                {"key": "document_id", "match": {"value": str(document_id)}},
                            ]
                        },
                    },
                    missing=True,
                )
