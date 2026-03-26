"""Application settings."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    project_name: str = "Student Performance Checker"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/student_checker"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60
    algorithm: str = "HS256"
    backend_cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    rate_limit_login: str = "10/minute"
    rate_limit_register: str = "5/minute"
    rate_limit_public_test: str = "30/minute"
    rate_limit_submission: str = "20/minute"
    max_allowed_violations: int = 3
    passing_score_percent: int = 60
    ocr_provider: str = "tesseract"
    ocr_language: str = "eng"
    tesseract_cmd: str | None = None
    log_level: str = "INFO"

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Allow comma-separated origins in environment variables."""
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("ocr_provider")
    @classmethod
    def validate_ocr_provider(cls, value: str) -> str:
        """Restrict OCR provider values to supported options."""
        normalized = value.strip().lower()
        if normalized not in {"tesseract", "none"}:
            raise ValueError("OCR_PROVIDER must be either 'tesseract' or 'none'.")
        return normalized


@lru_cache
def get_settings() -> Settings:
    """Return cached settings to avoid repeated environment parsing."""
    return Settings()
