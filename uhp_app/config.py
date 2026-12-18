"""Application configuration, driven by environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Config:
    """Settings read from the environment (see ``.env.example``)."""

    SECRET_KEY: str = field(default_factory=lambda: os.environ.get("SECRET_KEY", ""))
    # None means "SQLite file inside the Flask instance folder".
    SQLALCHEMY_DATABASE_URI: str | None = field(
        default_factory=lambda: os.environ.get("DATABASE_URL") or None
    )
    ALLOWED_EMAIL_DOMAIN: str = field(
        default_factory=lambda: os.environ.get("ALLOWED_EMAIL_DOMAIN", "").strip().lower()
    )
    SESSION_COOKIE_SECURE: bool = field(
        default_factory=lambda: _bool("SESSION_COOKIE_SECURE", True)
    )
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    SEED_DEMO_DATA: bool = field(default_factory=lambda: _bool("SEED_DEMO_DATA", False))
    DISPLAY_TIMEZONE: str = field(
        default_factory=lambda: os.environ.get("DISPLAY_TIMEZONE", "America/Los_Angeles")
    )
    # Minutes before an event starts that attendees may sign in.
    SIGN_IN_EARLY_MINUTES: int = 15
    # Lifetime of mobile API bearer tokens, in seconds (default 30 days).
    MOBILE_TOKEN_MAX_AGE: int = 30 * 24 * 3600
    TESTING: bool = False

    def as_mapping(self) -> dict[str, object]:
        return {k: v for k, v in self.__dict__.items() if v is not None}
