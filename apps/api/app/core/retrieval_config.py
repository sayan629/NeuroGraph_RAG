from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.services.chunking import ChunkingConfig
from app.services.embeddings import EmbeddingConfig


class RetrievalSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[4] / ".env",
        env_prefix="RETRIEVAL_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    max_file_bytes: int = Field(default=5_000_000, ge=1, le=20_000_000)
    max_batch_bytes: int = Field(default=10_000_000, ge=1, le=40_000_000)
    max_files: int = Field(default=8, ge=1, le=32)
    max_top_k: int = Field(default=50, ge=1, le=200)
    max_snapshot_chunks: int = Field(default=10000, ge=1, le=100000)
    bm25_k1: float = Field(default=1.2, gt=0, le=10)
    bm25_b: float = Field(default=0.75, ge=0, le=1)
    rrf_k: int = Field(default=60, ge=0, le=10000)
    candidate_depth: int = Field(default=30, ge=1, le=200)
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
