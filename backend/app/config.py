"""Application configuration loaded from environment variables with safe defaults."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Centralized settings object that works without a .env file or API keys."""

    def __init__(self) -> None:
        self.app_name: str = "CareVaani API"
        self.app_tagline: str = "Your Voice. Your Companion. Your Care."
        self.version: str = "1.0.0"
        self.environment: str = os.getenv("ENVIRONMENT", "development")

        # Database: defaults to local SQLite only if explicitly requested or fallback in dev;
        # Docker Compose sets DATABASE_URL to PostgreSQL.
        self.database_url: str = os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://carevaani:carevaani@localhost:5432/carevaani",
        )

        # Security: safe dev fallback so hackathon startup never crashes without .env
        self.secret_key: str = os.getenv(
            "SECRET_KEY",
            "carevaani-dev-insecure-secret-change-for-production",
        )
        self.jwt_algorithm: str = "HS256"
        self.access_token_expire_minutes: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
        )

        # AI / Engine configuration (reserved for user-implemented Intelligence Engine)
        self.claude_api_key: str = os.getenv("CLAUDE_API_KEY", "")

        # Optional Twilio notification provider
        self.twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "")
        self.twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "")
        self.twilio_phone_number: str = os.getenv("TWILIO_PHONE_NUMBER", "")

        # CORS origins
        raw_origins = os.getenv(
            "FRONTEND_ORIGINS",
            "http://localhost:3000,http://localhost:8000,http://127.0.0.1:3000,http://127.0.0.1:8000",
        )
        self.frontend_origins: List[str] = [
            o.strip() for o in raw_origins.split(",") if o.strip()
        ]

        # Scheduler toggle (disabled in unit tests if needed)
        self.enable_scheduler: bool = os.getenv("ENABLE_SCHEDULER", "true").lower() == "true"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()

