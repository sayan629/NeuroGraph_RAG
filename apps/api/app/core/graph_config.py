from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config import ROOT
from app.services.graph_extraction import RelationRule


class GraphSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="GRAPH_", env_file=ROOT / ".env", extra="ignore")

    schema_version: str = Field(default="graph-v1", min_length=1, max_length=32)
    entity_type_patterns: dict[str, str] = Field(default_factory=dict)
    relation_rules: list[RelationRule] = Field(default_factory=list)
    max_traversal_depth: int = Field(default=3, ge=1, le=5)
    max_page_size: int = Field(default=100, ge=1, le=500)
    batch_size: int = Field(default=200, ge=1, le=1000)


class GraphExtractionMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_extractor_name: str
    entity_extractor_version: str
    relation_extractor_name: str
    relation_extractor_version: str
    entity_type_patterns: dict[str, str]
    relation_rules: list[RelationRule]
