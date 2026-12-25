"""Settings, read from the environment once per process."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = field(repr=False)  # keep secrets out of logs
    gemini_model: str
    gemini_timeout_seconds: float
    session_secret: str = field(repr=False)
    database_url: str = field(repr=False)
    on_vercel: bool
    # Gemini calls. All of these are checked before every single request to Google.
    visitor_gap_seconds: int
    visitor_calls_per_minute: int
    visitor_calls_per_day: int
    network_calls_per_day: int
    site_calls_per_minute: int
    site_calls_per_hour: int
    site_calls_per_day: int
    site_calls_per_month: int
    # Any API request, model or not.
    requests_per_minute: int


@lru_cache
def get_settings() -> Settings:
    env = os.environ.get

    def number(name: str, default: int) -> int:
        return int(env(name) or default)

    return Settings(
        gemini_api_key=(env("GEMINI_API_KEY") or "").strip(),
        gemini_model=env("GEMINI_MODEL") or "gemini-3.5-flash-lite",
        gemini_timeout_seconds=float(env("GEMINI_TIMEOUT_SECONDS") or 8),
        session_secret=env("SESSION_SECRET") or "",
        database_url=env("DATABASE_URL") or "",
        on_vercel=bool(env("VERCEL")),
        visitor_gap_seconds=number("VISITOR_GAP_SECONDS", 2),
        visitor_calls_per_minute=number("VISITOR_CALLS_PER_MINUTE", 5),
        visitor_calls_per_day=number("VISITOR_CALLS_PER_DAY", 20),
        network_calls_per_day=number("NETWORK_CALLS_PER_DAY", 60),
        # The free tier of Gemini 3.5 Flash-Lite allows 15 a minute.
        site_calls_per_minute=number("SITE_CALLS_PER_MINUTE", 12),
        site_calls_per_hour=number("SITE_CALLS_PER_HOUR", 60),
        site_calls_per_day=number("SITE_CALLS_PER_DAY", 250),
        site_calls_per_month=number("SITE_CALLS_PER_MONTH", 3000),
        requests_per_minute=number("REQUESTS_PER_MINUTE", 40),
    )
