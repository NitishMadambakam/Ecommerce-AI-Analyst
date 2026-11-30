from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseSettings):

    # ==========================================
    # PROVIDER CONFIGURATION
    # ==========================================

    llm_provider: Literal["gemini"] = "gemini"

    llm_model: str = Field(min_length=1)

    gemini_api_key: SecretStr

    # ==========================================
    # GENERATION CONFIGURATION
    # ==========================================

    llm_temperature: float = Field(
        default=0.0,
        ge=0,
        le=1
    )

    llm_timeout_seconds: int = Field(
        default=60,
        gt=0
    )

    llm_max_retries: int = Field(
        default=2,
        ge=0
    )

    # ==========================================
    # RATE LIMIT CONFIGURATION
    # ==========================================

    llm_rpm: int = Field(gt=0)

    llm_tpm: int = Field(gt=0)

    llm_rpd: int = Field(gt=0)

    # ==========================================
    # ENVIRONMENT CONFIGURATION
    # ==========================================

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        frozen=True
    )

    # ==========================================
    # CUSTOM VALIDATION
    # ==========================================

    @field_validator("gemini_api_key")
    @classmethod
    def validate_api_key(cls, value: SecretStr):

        api_key = value.get_secret_value().strip()

        if not api_key:
            raise ValueError("Gemini API key cannot be empty.")

        if api_key == "your_actual_api_key":
            raise ValueError("Replace the placeholder API key.")

        return SecretStr(api_key)

    @field_validator("llm_model")
    @classmethod
    def validate_model(cls, value: str):

        model = value.strip()

        if not model.startswith("gemini-"):
            raise ValueError("Invalid Gemini model name.")

        return model

    # ==========================================
    # SAFE CONFIGURATION SUMMARY
    # ==========================================

    def get_summary(self):

        return {
            "provider": self.llm_provider,
            "model": self.llm_model,
            "api_key": "Configured (Hidden)",
            "temperature": self.llm_temperature,
            "timeout_seconds": self.llm_timeout_seconds,
            "max_retries": self.llm_max_retries,
            "requests_per_minute": self.llm_rpm,
            "tokens_per_minute": self.llm_tpm,
            "requests_per_day": self.llm_rpd
        }


# ==========================================
# CACHED CONFIGURATION INSTANCE
# ==========================================

@lru_cache(maxsize=1)
def get_llm_config() -> LLMConfig:

    return LLMConfig()