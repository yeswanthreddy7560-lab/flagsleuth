from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from the repository-root .env file."""

    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "FlagSleuth"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = True
    api_prefix: str = "/api"

    database_url: str = f"sqlite:///{(REPO_ROOT / 'flagsleuth.db').as_posix()}"
    jwt_secret: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "flagsleuth"
    jwt_audience: str = "flagsleuth-api"
    access_token_expire_minutes: int = 12 * 60

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    allowed_hosts: str = ""
    max_request_bytes: int = 1_048_576

    # Flagsmith server-side configuration. None of these values may reach the browser.
    flagsmith_api_url: str = "https://api.flagsmith.com"
    flagsmith_api_token: str = ""
    flagsmith_environment_api_key: str = ""
    flagsmith_server_key: str = ""
    flagsleuth_project_name: str = "flagsleuth-demo"
    flagsleuth_environment_name: str = "staging"

    # The LLM is optional. The deterministic engine never depends on it.
    llm_provider: Literal["none", "openai", "openai_compatible", "anthropic"] = "none"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""

    rate_limit_per_minute: int = 120
    experiment_budget: int = 64
    experiment_timeout_seconds: int = 45
    experiment_repeats: int = 2
    exhaustive_limit: int = 256
    retest_attempts: int = 3

    # Explicit, clearly labelled fallback for local development without
    # Flagsmith credentials. The UI and reports must show synthetic data.
    demo_mode: bool = Field(
        default=False,
        validation_alias=AliasChoices("FLAGSLEUTH_DEMO_MODE", "DEMO_MODE"),
    )
    log_level: str = "INFO"

    seed_admin_email: str = "admin@flagsleuth.local"
    seed_admin_password: str = "flagsleuth-demo"

    @field_validator("flagsmith_api_url", "llm_base_url")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_host_list(self) -> list[str]:
        return [host.strip() for host in self.allowed_hosts.split(",") if host.strip()]

    @property
    def flagsmith_configured(self) -> bool:
        return bool(self.flagsmith_api_token)

    @property
    def llm_configured(self) -> bool:
        return self.llm_provider != "none" and bool(self.llm_api_key) and bool(self.llm_model)

    def require_flagsmith(self) -> None:
        if not self.flagsmith_api_token:
            raise RuntimeError(
                "FLAGSMITH_API_TOKEN is not set. Add it to .env before using Flagsmith features."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
