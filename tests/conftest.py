"""Tests never reach Gemini: HTTP to it is replaced, and any other call fails."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import limits, llm
from backend.app import app
from backend.config import get_settings


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for name in ("GEMINI_API_KEY", "DATABASE_URL", "VERCEL", "SESSION_SECRET"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VISITOR_GAP_SECONDS", "0")
    monkeypatch.setenv("REQUESTS_PER_MINUTE", "1000")
    monkeypatch.setattr(limits, "_flood", limits.MemoryCounters())
    monkeypatch.setattr(llm, "_paused_until", 0.0)

    def no_network(*_, **__):
        raise AssertionError("a test tried to reach the network")

    monkeypatch.setattr(httpx, "post", no_network)
    get_settings.cache_clear()
    limits.get_counters.cache_clear()
    yield
    get_settings.cache_clear()
    limits.get_counters.cache_clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def gemini(monkeypatch):
    """A stand-in for Google. Set `.data` (or `.status`), read `.calls`."""

    class Fake:
        data: dict = {}
        status = 200
        calls: list = []

    fake = Fake()
    fake.calls = []

    def post(url, **kwargs):
        fake.calls.append({"url": url, **kwargs})
        full = {"intent": "unclear", "product": "NONE", "amount": 0, "years": 0, "answer": "", **fake.data}
        body = {"candidates": [{"content": {"parts": [{"text": json.dumps(full)}]}}]}
        return httpx.Response(fake.status, json=body)

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(httpx, "post", post)
    get_settings.cache_clear()
    return fake


class Chat:
    """A browser: carries the state and sends it back."""

    def __init__(self, client, customer="C001", lang="en"):
        self.client, self.lang = client, lang
        self.last = client.post("/api/session", json={"customer_id": customer, "lang": lang}).json()

    def say(self, message, **extra):
        r = self.client.post("/api/chat", json={
            "state": self.last["state"], "message": message, "lang": self.lang, **extra})
        assert r.status_code == 200, r.text
        self.last = r.json()
        return self.last

    def otp(self, otp):
        r = self.client.post("/api/confirm", json={"state": self.last["state"], "otp": otp, "lang": self.lang})
        assert r.status_code == 200, r.text
        self.last = r.json()
        return self.last


@pytest.fixture
def chat(client):
    return lambda *args, **kwargs: Chat(client, *args, **kwargs)
