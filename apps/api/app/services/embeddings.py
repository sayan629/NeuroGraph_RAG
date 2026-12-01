import math
import os
import sys
from collections.abc import Sequence
from importlib import import_module
from threading import Lock
from typing import Any, Protocol

from pydantic import BaseModel, Field


class EmbeddingUnavailable(RuntimeError):
    pass


class EmbeddingConfig(BaseModel, frozen=True):
    model: str = "sentence-transformers/all-MiniLM-L6-v2"
    revision: str = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"
    dimension: int = Field(default=384, ge=1, le=65536)
    normalize: bool = True
    local_files_only: bool = True
    batch_size: int = Field(default=32, ge=1, le=256)

    def identity(self) -> dict[str, str | int | bool]:
        return {
            "model": self.model,
            "revision": self.revision,
            "dimension": self.dimension,
            "normalize": self.normalize,
            "distance": "Cosine",
            "tokenizer": "transformers-slow",
        }


class EmbeddingService(Protocol):
    config: EmbeddingConfig

    def embed_query(self, query: str) -> list[float]: ...

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...


def validate_vectors(vectors: list[list[float]], expected_count: int, dimension: int) -> None:
    if len(vectors) != expected_count or any(
        len(vector) != dimension or not all(math.isfinite(value) for value in vector)
        for vector in vectors
    ):
        raise EmbeddingUnavailable("Encoder returned invalid vectors")


class SentenceTransformerEmbeddings:
    def __init__(self, config: EmbeddingConfig) -> None:
        self.config = config
        self._lock = Lock()
        self._model: Any = None

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        if any(not text.strip() for text in texts):
            raise ValueError("Embedding input cannot be empty")
        try:
            with self._lock:
                if self._model is None:
                    if sys.platform == "win32":
                        # Keep the default CPU worker bounded on Windows.
                        os.environ.setdefault("OMP_NUM_THREADS", "1")
                        os.environ.setdefault("MKL_NUM_THREADS", "1")
                    cls = import_module("sentence_transformers").SentenceTransformer
                    self._model = cls(
                        self.config.model,
                        revision=self.config.revision,
                        device="cpu",
                        local_files_only=self.config.local_files_only,
                        trust_remote_code=False,
                        processor_kwargs={"use_fast": False},
                    )
                    dimension = getattr(self._model, "get_embedding_dimension", None)
                    if dimension is None:
                        dimension = self._model.get_sentence_embedding_dimension
                    if dimension() != self.config.dimension:
                        self._model = None
                        raise EmbeddingUnavailable("Configured encoder dimension does not match")
                encoded = self._model.encode(
                    list(texts),
                    batch_size=self.config.batch_size,
                    normalize_embeddings=self.config.normalize,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                )
            vectors: list[list[float]] = encoded.tolist()
            validate_vectors(vectors, len(texts), self.config.dimension)
        except (ImportError, OSError, RuntimeError, TypeError, ValueError) as exc:
            if isinstance(exc, EmbeddingUnavailable):
                raise
            raise EmbeddingUnavailable("Sentence Transformers encoder unavailable") from exc
        return vectors

    def embed_query(self, query: str) -> list[float]:
        return self.embed_documents([query])[0]
