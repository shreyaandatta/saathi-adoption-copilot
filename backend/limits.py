"""Who may spend a Gemini call, and how many there are to spend.

Every limit is checked and counted in one database transaction *before* a request
goes to Google, so parallel requests cannot slip past a cap and a refused request
uses nothing up. Counters live in Postgres because serverless instances share no
memory. If that database is missing or down in production, no calls are made:
the chat continues in basic mode, and the key is safe.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import logging
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from fastapi import Request

from .config import get_settings
from .session import secret_key

log = logging.getLogger("saathi")

MINUTE, HOUR, DAY = 60, 3600, 86400
MONTH = 30 * DAY


class LimitReached(Exception):
    pass


@dataclass(frozen=True)
class Limit:
    key: str
    window: int  # seconds
    most: int

    def bucket(self, now: float) -> str:
        return f"{self.key}:{self.window}:{int(now // self.window)}"


@dataclass(frozen=True)
class Visitor:
    """Keyed hashes, so no IP address is ever stored."""

    id: str
    network: str


# --- Who is asking ---


def client_address(request: Request) -> str:
    # Vercel sets this header itself and discards whatever the visitor sent. Anywhere
    # else X-Forwarded-For could be typed by the visitor, so only the peer counts.
    if get_settings().on_vercel:
        value = request.headers.get("x-vercel-forwarded-for", "").split(",")[0].strip()
    else:
        value = request.client.host if request.client else ""
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return "unknown"
    if address.version == 6:
        if address.ipv4_mapped:
            return str(address.ipv4_mapped)
        # One household usually gets a whole /64, so a single address means little.
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


def identify(request: Request) -> Visitor:
    address = client_address(request)
    try:
        net = ipaddress.ip_network(address)
        network = str(net.supernet(new_prefix=24 if net.version == 4 else 48))
    except ValueError:
        network = address
    key = secret_key("visitor")

    def digest(value: str) -> str:
        return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:32]

    return Visitor(digest(address), digest("network " + network))


# --- Counters ---


class Counters(Protocol):
    def take(self, limits: list[Limit]) -> bool:
        """Count one use against every limit, or none of them if any is full."""


class MemoryCounters:
    """For local development and tests: one process only."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: OrderedDict[str, int] = OrderedDict()

    def take(self, limits: list[Limit]) -> bool:
        now = time.time()
        keys = [limit.bucket(now) for limit in limits]
        with self._lock:
            if any(self._counts.get(k, 0) >= limit.most for k, limit in zip(keys, limits)):
                return False
            for k in keys:
                self._counts[k] = self._counts.pop(k, 0) + 1
            while len(self._counts) > 20_000:
                self._counts.popitem(last=False)
            return True


class PostgresCounters:
    def __init__(self, url: str) -> None:
        self._url = url
        self._ready = False

    def take(self, limits: list[Limit]) -> bool:
        import psycopg

        # prepare_threshold=None: poolers in transaction mode cannot keep statements.
        with psycopg.connect(self._url, connect_timeout=5, prepare_threshold=None) as conn:
            if not self._ready:
                # Two instances creating the table at once would clash, IF NOT EXISTS or not.
                conn.execute("SELECT pg_advisory_xact_lock(hashtext('saathi_usage'))")
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS saathi_usage ("
                    " bucket text PRIMARY KEY, uses int NOT NULL, expires_at timestamptz NOT NULL)"
                )
                conn.commit()
                self._ready = True
            now = time.time()
            for limit in limits:
                # The upsert locks the row until commit, so rivals wait and then see
                # the new count. Everyone locks in the same order: no deadlocks.
                row = limit.most > 0 and conn.execute(
                    "INSERT INTO saathi_usage AS u (bucket, uses, expires_at)"
                    " VALUES (%s, 1, now() + make_interval(secs => %s))"
                    " ON CONFLICT (bucket) DO UPDATE SET uses = u.uses + 1 WHERE u.uses < %s"
                    " RETURNING uses",
                    (limit.bucket(now), limit.window, limit.most),
                ).fetchone()
                if not row:
                    conn.rollback()
                    return False
            conn.commit()
            if row[0] == 1:  # first call of a new minute: tidy up
                conn.execute("DELETE FROM saathi_usage WHERE expires_at < now()")
            return True


@lru_cache
def get_counters() -> Counters | None:
    s = get_settings()
    if s.database_url:
        return PostgresCounters(s.database_url)
    if s.on_vercel:
        log.error("DATABASE_URL is not set: Gemini stays off, because its limits could not be enforced")
        return None
    return MemoryCounters()


def ai_available() -> bool:
    return bool(get_settings().gemini_api_key) and get_counters() is not None


def reserve_gemini_call(visitor: Visitor) -> None:
    """Count one request to Gemini, or raise LimitReached. Failed requests stay counted."""
    s = get_settings()
    counters = get_counters()
    if counters is None:
        raise LimitReached("no counters")
    limits = [
        Limit(f"visitor:{visitor.id}", s.visitor_gap_seconds, 1),
        Limit(f"visitor:{visitor.id}", MINUTE, s.visitor_calls_per_minute),
        Limit(f"visitor:{visitor.id}", DAY, s.visitor_calls_per_day),
        Limit(f"network:{visitor.network}", DAY, s.network_calls_per_day),
        Limit("site", MONTH, s.site_calls_per_month),
        Limit("site", DAY, s.site_calls_per_day),
        Limit("site", HOUR, s.site_calls_per_hour),
        Limit("site", MINUTE, s.site_calls_per_minute),
    ]
    try:
        allowed = counters.take([limit for limit in limits if limit.window > 0])
    except Exception as e:
        # Fail closed. The type only: a database error can contain the address.
        log.error("Usage counters failed (%s): no Gemini call made", type(e).__name__)
        raise LimitReached("counters failed") from None
    if not allowed:
        raise LimitReached("limit")


# --- Any request ---

_flood = MemoryCounters()


def too_many_requests(visitor: Visitor) -> bool:
    """A cheap brake on floods. Per instance: it protects compute, not the key."""
    return not _flood.take([Limit(f"requests:{visitor.id}", MINUTE, get_settings().requests_per_minute)])
