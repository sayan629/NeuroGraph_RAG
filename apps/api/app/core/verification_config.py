from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config import ROOT


class VerificationSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VERIFICATION_", env_file=ROOT / ".env", extra="ignore"
    )

    verifier_name: str = Field(default="deterministic-lexical", min_length=1, max_length=128)
    configuration_version: str = Field(default="lexical-v1", min_length=1, max_length=64)
    max_batch_size: int = Field(default=50, ge=1, le=100)
    max_page_size: int = Field(default=100, ge=1, le=200)
    max_relation_evidence: int = Field(default=1000, ge=1, le=10_000)
    max_source_characters: int = Field(default=8192, ge=256, le=32768)
    context_window_characters: int = Field(default=128, ge=0, le=2048)
    timeout_seconds: float = Field(default=5.0, gt=0, le=60)
