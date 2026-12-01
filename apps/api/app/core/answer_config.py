import hashlib
import json

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config import ROOT


class AnswerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANSWER_", env_file=ROOT / ".env", extra="ignore")

    provider: str = Field(default="unavailable", min_length=1, max_length=128)
    base_url: str | None = Field(default=None, max_length=2048)
    api_key: SecretStr | None = None
    model: str | None = Field(default=None, max_length=256)
    temperature: float = Field(default=0.0, ge=0, le=2)
    max_output_tokens: int = Field(default=2048, ge=1, le=16_384)
    timeout_seconds: float = Field(default=30, gt=0, le=600)
    retry_limit: int = Field(default=1, ge=0, le=5)
    prompt_version: str = Field(default="grounded-claims-v1", min_length=1, max_length=64)
    configuration_version: str = Field(default="answer-v1", min_length=1, max_length=64)
    verification_configuration_version: str = Field(
        default="claim-lexical-v1", min_length=1, max_length=64
    )
    max_claims: int = Field(default=20, ge=1, le=20)
    max_evidence_per_claim: int = Field(default=20, ge=1, le=20)
    max_evidence_total: int = Field(default=200, ge=1, le=200)
    max_source_characters: int = Field(default=32_768, ge=1, le=32_768)
    max_total_source_characters: int = Field(default=131_072, ge=1, le=262_144)
    citation_coverage_threshold: float = Field(default=1.0, ge=0, le=1)
    require_verified_phase7_handoff: bool = True
    allow_ablation_handoff: bool = False
    idempotency_window_seconds: int = Field(default=86400, ge=1, le=604800)

    @property
    def provider_available(self) -> bool:
        return (
            self.provider.casefold() == "openai-compatible"
            and self.base_url is not None
            and self.model is not None
        )

    @property
    def configuration_digest(self) -> str:
        material = {
            "provider": self.provider,
            "base_url": self.base_url,
            "model": self.model,
            "temperature": self.temperature,
            "max_output_tokens": self.max_output_tokens,
            "timeout_seconds": self.timeout_seconds,
            "retry_limit": self.retry_limit,
            "prompt_version": self.prompt_version,
            "configuration_version": self.configuration_version,
            "verification_configuration_version": self.verification_configuration_version,
            "citation_coverage_threshold": self.citation_coverage_threshold,
        }
        return hashlib.sha256(
            json.dumps(material, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    def configuration_response(self) -> dict[str, object]:
        return {
            "provider": self.provider,
            "model": self.model,
            "temperature": self.temperature,
            "max_output_tokens": self.max_output_tokens,
            "timeout_seconds": self.timeout_seconds,
            "retry_limit": self.retry_limit,
            "prompt_version": self.prompt_version,
            "generation_configuration_version": self.configuration_version,
            "verification_configuration_version": self.verification_configuration_version,
            "verifier_name": "deterministic-lexical-claim",
            "verifier_version": "1",
            "provider_available": self.provider_available,
            "paid_provider_assumed": False,
        }
