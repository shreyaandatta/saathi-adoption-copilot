"""Rules, journey and consent-gate tests. No API key or network needed."""

import pytest
from fastapi.testclient import TestClient

from backend import agent, journey, rules
from backend.app import app
from backend.store import Store


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def store():
    return Store()


@pytest.fixture
def client():
    return TestClient(app)


def test_illustration_formulas():
    assert journey.fd_maturity(10000, 0.068, 2) == pytest.approx(11406.24)
    assert journey.term_premium(2500000, 45) == 1125
    assert journey.sip_future_value(1000, 0.12, 1) == pytest.approx(12809.33, abs=0.01)


def test_eligibility(store):
    farmer = store.customer("C003")
    assert not rules.is_eligible(farmer, store.product("FD"))
    assert not rules.is_eligible(farmer, store.product("TERM"))
    assert rules.is_eligible(farmer, store.product("SIP"))


def test_idle_money_journey(client):
    r = client.post("/api/chat", json={"customer_id": "C001", "message": "I have some money just sitting there, what can I do?"}).json()
    assert r["pending"] == "FD"
    r = client.post("/api/chat", json={"customer_id": "C001", "message": "yes", "pending": "FD"}).json()
    ok = client.post("/api/confirm", json={"customer_id": "C001", "otp": "1234", "action": r["proposal"]}).json()
    assert ok["ok"]


@pytest.mark.parametrize("msg", ["no, don't do it", "no, don’t do it", "I changed my mind", "nahi", "not now", "ok no, cancel"])
def test_refusal_never_stages(store, msg):
    out = agent.handle(store, "C001", msg, pending="FD")
    assert out["proposal"] is None and out["pending"] is None


@pytest.mark.parametrize("msg", ["yes", "haan", "ok go ahead", "theek hai"])
def test_yes_stages(store, msg):
    assert agent.handle(store, "C001", msg, pending="FD")["proposal"]["product_code"] == "FD"


@pytest.mark.parametrize("msg", ["can I change the tenure?", "which book explains this?"])
def test_substrings_are_not_a_yes(store, msg):
    assert agent.handle(store, "C001", msg, pending="FD")["proposal"] is None


def test_wrong_otp(client):
    r = client.post("/api/confirm", json={"customer_id": "C001", "otp": "0000", "action": {"product_code": "FD"}}).json()
    assert not r["ok"]


def test_client_cannot_forge_an_ineligible_action(client):
    forged = {"product_code": "FD", "product_name": "Anything", "amount": 1e9}
    r = client.post("/api/confirm", json={"customer_id": "C003", "otp": "1234", "action": forged}).json()
    assert not r["ok"]


def test_client_cannot_rename_product(client):
    forged = {"product_code": "FD", "product_name": "Free Gold"}
    r = client.post("/api/confirm", json={"customer_id": "C001", "otp": "1234", "action": forged}).json()
    assert r["ok"] and "Free Gold" not in r["message"]


def test_unknown_customer_is_404(client):
    assert client.post("/api/chat", json={"customer_id": "X", "message": "hi"}).status_code == 404
    assert client.post("/api/confirm", json={"customer_id": "X", "otp": "1"}).status_code == 404
