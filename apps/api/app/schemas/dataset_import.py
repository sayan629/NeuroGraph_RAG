"""Non-evaluation contracts for the MuSiQue staging importer."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DatasetImportStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    import_id: UUID
    cohort: str
    status: Literal[
        "validated",
        "staging",
        "staged",
        "vectors_ready",
        "graph_synced",
        "published_pending_verification",
        "ready",
        "failed",
        "quarantined",
        "withdrawal_pending",
        "withdrawn",
    ]
    expected_paragraphs: int = Field(ge=0)
    completed_paragraphs: int = Field(ge=0)
    expected_chunks: int = Field(ge=0)
    completed_chunks: int = Field(ge=0)
    vector_points: int = Field(ge=0)
    updated_at: datetime
