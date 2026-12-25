"""Conversation state, carried by the browser and signed by the server.

The backend keeps no memory, which suits serverless, but it must not believe
what a browser sends back either. The state is therefore signed: the browser can
return it, but cannot stage an action, change an amount or fake a booking.
A signature does not stop someone replaying an *older* genuine state. With mock
money that is harmless; a real bank would keep this server-side.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time

from .config import get_settings

LIFETIME_SECONDS = 2 * 3600
_process_secret = secrets.token_hex(32)


class BadState(Exception):
    """The state is forged, damaged, expired, or from before a secret change."""


def secret_key(purpose: str) -> bytes:
    s = get_settings()
    secret = s.session_secret or s.gemini_api_key or _process_secret
    return hmac.digest(secret.encode(), f"saathi {purpose}".encode(), hashlib.sha256)


def _sign(body: bytes) -> bytes:
    return base64.urlsafe_b64encode(hmac.digest(secret_key("state"), body, hashlib.sha256))


def new_state(customer_id: str) -> dict:
    return {"customer": customer_id, "pending": None, "staged": None, "booked": []}


def dump(state: dict) -> str:
    payload = {**state, "exp": int(time.time()) + LIFETIME_SECONDS}
    body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode())
    return (body + b"." + _sign(body)).decode()


def load(token: str) -> dict:
    body, _, signature = token.encode().partition(b".")
    if not hmac.compare_digest(signature, _sign(body)):
        raise BadState
    state = json.loads(base64.urlsafe_b64decode(body))
    if state.pop("exp") < time.time():
        raise BadState
    return state
