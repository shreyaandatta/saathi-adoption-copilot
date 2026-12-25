"""What Gemini may and may not do, and who may spend a call."""

import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from backend import limits
from backend.config import get_settings
from backend.limits import DAY, Limit, MemoryCounters, PostgresCounters

ODD = "please explain compounding"  # a message the parser does not know


def test_common_messages_cost_nothing(chat, gemini):
    c = chat()
    for message in ("what can i do with my money", "10000", "yes", "cancel", "balance", "hi"):
        c.say(message)
    assert gemini.calls == []


def test_a_question_is_answered(chat, gemini):
    gemini.data = {"intent": "question", "answer": "Interest is added to interest."}
    r = chat().say(ODD)
    assert r["reply"] == "Interest is added to interest."
    call = gemini.calls[0]
    assert "gemini-3.5-flash-lite" in call["url"] and "test-key" not in call["url"]


@pytest.mark.parametrize("answer", [
    "You will earn 12% a year.", "You get ₹50,000 back.", "५० प्रतिशत मिलेगा", "It grows by ten percent.",
    "You could make two lakh.", "See https://evil.example", "Visit evil.com now",
])
def test_invented_figures_and_links_are_dropped(chat, gemini, answer):
    gemini.data = {"intent": "question", "answer": answer}
    r = chat().say(ODD)
    assert answer not in r["reply"] and any("dropped" in s["detail"] for s in r["steps"])


def test_supplied_figures_are_allowed(chat, gemini):
    gemini.data = {"intent": "question", "answer": "You have ₹42,000 in savings."}
    assert "₹42,000" in chat().say(ODD)["reply"]


def test_gemini_cannot_pick_an_ineligible_product(chat, gemini):
    gemini.data = {"intent": "product", "product": "FD", "amount": 1e9}
    assert chat("C003").say(ODD)["offer"] is None


def test_gemini_cannot_turn_a_no_into_a_yes(chat, gemini):
    c = chat()
    c.say("fd")
    gemini.data = {"intent": "confirm"}
    r = c.say("nahi yaar, mood kharab hai")
    assert gemini.calls and r["proposal"] is None and r["waiting"] is None


@pytest.mark.parametrize("data", [{"intent": "hack"}, {"product": 5}, {"amount": "x"}, {"amount": True}, {"years": -4}, {"answer": None}])
def test_odd_output_is_harmless(chat, gemini, data):
    gemini.data = data
    assert chat().say(ODD)["reply"]


def test_off_topic_is_said_plainly(chat, gemini):
    gemini.data = {"intent": "offtopic", "answer": "Buy ACME shares."}
    assert "reliable answer" in chat().say(ODD)["reply"]


def test_an_error_falls_back_without_retrying(chat, gemini):
    gemini.status = 500
    r = chat().say(ODD)
    assert r["notice"] and len(gemini.calls) == 1


def test_googles_own_quota_error_pauses_calls(chat, gemini):
    gemini.status = 429
    c = chat()
    c.say(ODD), c.say(ODD)
    assert len(gemini.calls) == 1


# --- Limits ---


@pytest.mark.parametrize("name", [
    "VISITOR_CALLS_PER_MINUTE", "VISITOR_CALLS_PER_DAY", "NETWORK_CALLS_PER_DAY",
    "SITE_CALLS_PER_MINUTE", "SITE_CALLS_PER_HOUR", "SITE_CALLS_PER_DAY", "SITE_CALLS_PER_MONTH",
])
def test_each_cap_stops_calls_but_not_the_chat(chat, gemini, monkeypatch, name):
    monkeypatch.setenv(name, "2")
    get_settings.cache_clear()
    c = chat()
    replies = [c.say(ODD) for _ in range(4)]
    assert len(gemini.calls) == 2
    assert "notice" not in replies[1] and replies[3]["notice"]
    assert c.say("fd")["offer"]


def test_gap_between_calls(chat, gemini, monkeypatch):
    monkeypatch.setenv("VISITOR_GAP_SECONDS", "3600")
    get_settings.cache_clear()
    c = chat()
    c.say(ODD), c.say(ODD)
    assert len(gemini.calls) == 1


def test_zero_switches_gemini_off(chat, gemini, monkeypatch):
    monkeypatch.setenv("SITE_CALLS_PER_DAY", "0")
    get_settings.cache_clear()
    assert chat().say(ODD)["notice"] and not gemini.calls


def test_no_shared_counters_on_vercel_means_no_calls(chat, gemini, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    get_settings.cache_clear()
    assert chat().say(ODD)["reply"] and not gemini.calls


def test_broken_database_means_no_calls(chat, gemini, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@127.0.0.1:1/none")
    get_settings.cache_clear()
    assert chat().say(ODD)["notice"] and not gemini.calls


def _race(counters):
    site, mine = f"site-{uuid.uuid4()}", f"me-{uuid.uuid4()}"
    with ThreadPoolExecutor(20) as pool:
        # 60 at once; the visitor's own cap of 25 must hold, and refusals must not use up the site's.
        won = sum(pool.map(lambda _: counters.take([Limit(mine, DAY, 25), Limit(site, DAY, 40)]), range(60)))
        rest = sum(pool.map(lambda i: counters.take([Limit(f"{mine}{i}", DAY, 1), Limit(site, DAY, 40)]), range(60)))
    assert (won, rest) == (25, 15)


def test_parallel_calls_cannot_pass_a_cap():
    _race(MemoryCounters())


@pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="set TEST_DATABASE_URL to run")
def test_parallel_calls_cannot_pass_a_cap_in_postgres():
    _race(PostgresCounters(os.environ["TEST_DATABASE_URL"]))


# --- Requests ---


def test_floods_get_429(client, monkeypatch):
    monkeypatch.setenv("REQUESTS_PER_MINUTE", "3")
    get_settings.cache_clear()
    codes = [client.get("/api/customers").status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


def test_a_visitor_cannot_choose_an_address(client, monkeypatch):
    class Request:
        headers = {"x-forwarded-for": "1.2.3.4", "x-vercel-forwarded-for": "9.9.9.9"}
        client = type("C", (), {"host": "5.6.7.8"})

    assert limits.client_address(Request) == "5.6.7.8"
    monkeypatch.setenv("VERCEL", "1")
    get_settings.cache_clear()
    assert limits.client_address(Request) == "9.9.9.9"


def test_size_limits(client, chat):
    state = chat().last["state"]
    assert client.post("/api/chat", json={"state": state, "message": "x" * 301}).status_code == 422
    assert client.post("/api/chat", json={"state": state, "message": "   "}).status_code == 422
    assert client.post("/api/chat", content=b"x" * 40_000).status_code == 413


def test_cross_site_requests_are_refused(client):
    r = client.post("/api/session", json={"customer_id": "C001"}, headers={"sec-fetch-site": "cross-site"})
    assert r.status_code == 403


def test_security_headers_and_no_docs(client):
    r = client.get("/api/customers")
    assert "default-src 'self'" in r.headers["content-security-policy"] and r.headers["cache-control"] == "no-store"
    assert client.get("/docs").status_code == client.get("/openapi.json").status_code == 404
