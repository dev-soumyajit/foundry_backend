"""
config/settings.py
──────────────────
Centralised Foundry application configuration.
All values are loaded from environment variables / .env file.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Immutable application settings sourced from .env"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────────────
    LLM_PROVIDER: str = "groq"  # "openai" | "groq"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # ── MongoDB ──────────────────────────────────────────
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "foundry"

    # ── ChromaDB ─────────────────────────────────────────
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001

    # ── JWT ───────────────────────────────────────────────
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 1440
    JWT_ACCESS_EXPIRATION_MINUTES: int = 15
    JWT_REFRESH_EXPIRATION_DAYS: int = 30

    # ── OAuth ──────────────────────────────────────────────
    GOOGLE_CLIENT_ID: str = ""
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_REDIRECT_URI: str = "http://localhost:5173/auth/github/callback"

    # ── Email (Resend) ────────────────────────────────────
    RESEND_API_KEY: str = ""
    RESEND_FROM_EMAIL: str = "Foundry <noreply@yourdomain.com>"
    OTP_EXPIRATION_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 5

    # ── App ───────────────────────────────────────────────
    APP_ENV: str = "development"
    APP_PORT: int = 8000
    LOG_LEVEL: str = "DEBUG"
    CORS_ORIGINS: str = '["http://localhost:3000","http://localhost:5173"]'

    # ── Files ─────────────────────────────────────────────
    PITCH_DECK_DIR: str = "./generated_decks"

    # ── Helpers ───────────────────────────────────────────
    @property
    def cors_origin_list(self) -> List[str]:
        """Parse CORS_ORIGINS JSON string into a Python list."""
        try:
            return json.loads(self.CORS_ORIGINS)
        except (json.JSONDecodeError, TypeError):
            return ["*"]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


@lru_cache()
def get_settings() -> Settings:
    """Cached singleton so we only read .env once."""
    return Settings()
