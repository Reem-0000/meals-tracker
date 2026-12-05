"""Application configuration via Pydantic BaseSettings with production guards."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_DEV_SECRET = "dev-insecure-secret-change-in-production"
_KNOWN_WEAK_SECRETS = {
    _DEFAULT_DEV_SECRET,
    "change-me-in-production-use-a-long-random-string",
    "secret",
    "changeme",
}


class Settings(BaseSettings):
    """Typed environment configuration for the Meals Tracker backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Meals Tracker"
    app_env: Literal["development", "production", "test"] = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:8000",
            "capacitor://localhost",
            "http://localhost",
        ]
    )

    # Security
    jwt_secret: str = _DEFAULT_DEV_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days
    invite_code: str = ""
    trust_proxy_headers: bool = False
    auth_rate_limit_max_requests: int = 20
    auth_rate_limit_window_seconds: int = 60

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/meals_tracker.db"

    # AI Provider
    ai_provider: Literal["agy", "mock"] = "agy"
    agy_effort: Literal["low", "medium", "high"] = "medium"
    agy_timeout_seconds: int = 120
    agy_binary: str = "agy"

    # Static frontend bundle path (optional, for single-port self-hosting)
    frontend_dist_dir: Path = Path(__file__).resolve().parents[3] / "frontend" / "dist"

    @model_validator(mode="after")
    def validate_production_security(self) -> Settings:
        """Reject default or short JWT secrets when running in production."""
        if self.app_env == "production":
            secret = self.jwt_secret.strip()
            if len(secret) < 32 or secret in _KNOWN_WEAK_SECRETS:
                raise ValueError(
                    "JWT_SECRET must be a strong random string (>= 32 chars) in production."
                )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
