"""Rules, journey, parser and consent gate."""

import base64
import json

import pytest

from backend import journey, nlu, rules, session, texts
from backend.store import Store


@pytest.fixture
def store():
    return Store()


# --- Numbers and rules ---


def test_illustration_formulas():
    assert journey.fd_maturity(10000, 0.068, 2) == pytest.approx(11406.24)
    assert journey.term_premium(2500000, 45) == 1125
    assert journey.sip_future_value(1000, 0.12, 1) == pytest.approx(12809.33, abs=0.01)


@pytest.mark.parametrize("n,text", [(0, "₹0"), (999, "₹999"), (42000, "₹42,000"), (100000, "₹1,00,000"), (2500000, "₹25,00,000")])
def test_indian_digit_grouping(n, text):
    assert texts.rupees(n) == text


def test_eligibility(store):
    farmer = store.customer("C003")
    assert not rules.is_eligible(farmer, store.product("FD"))
    assert not rules.is_eligible(farmer, store.product("TERM"))
    assert rules.is_eligible(farmer, store.product("SIP"))


def test_fd_suggestion_leaves_a_cushion(store):
    ramesh = store.customer("C001")
    assert rules.suggested_amount(ramesh, store.product("FD")) == 29000


def test_terms_are_kept_in_range(store):
    ramesh, fd = store.customer("C001"), store.product("FD")
    assert rules.settle_terms(ramesh, fd, 9e9, 99) == ({"product_code": "FD", "amount": 42000, "years": 10}, True)
    assert rules.settle_terms(ramesh, fd, 15000, 3) == ({"product_code": "FD", "amount": 15000, "years": 3}, False)


def test_every_text_exists_in_every_language(store):
    for key, versions in texts._TEXT.items():
        assert set(versions) == set(texts.LANGUAGES), key
    for product in store.products.values():
        assert set(product["one_liner"]) == set(texts.LANGUAGES)


# --- Parser ---


@pytest.mark.parametrize("message,amount,years", [
    ("make it 10,000 for 3 years", 10000, 3), ("₹10k", 10000, None), ("2.5 lakh ka FD", 250000, None),
    ("५००० रुपये 2 साल", 5000, 2), ("24 months", None, 2), ("25 lakh cover", 2500000, None), ("5 saal", None, 5),
])
def test_amounts_and_years(message, amount, years):
    m = nlu.parse(message, waiting=True)
    assert (m.amount, m.years) == (amount, years)


@pytest.mark.parametrize("message,intent,sure", [
    ("I have some money just sitting there, what can I do?", "recommend", True),
    ("Tell me about SIP", "product", True), ("what is my balance", "balance", True),
    ("मेरे पैसे का क्या करूँ", "recommend", True), ("एफडी के बारे में बताओ", "product", True),
    ("hi, what can you do", "greet", True), ("uh", "unclear", False), ("is SIP safe?", "product", False),
])
def test_parser(message, intent, sure):
    m = nlu.parse(message)
    assert (m.intent, m.sure) == (intent, sure)


# --- Journey ---


def test_opens_with_a_nudge(chat):
    assert "₹42,000" in chat().last["reply"]


def test_idle_money_journey(chat):
    c = chat()
    offer = c.say("I have some money just sitting there, what can I do?")["offer"]
    assert offer["product_code"] == "FD" and offer["amount"] == 29000 and len(offer["series"]) == 3
    assert c.say("make it 20000 for 3 years")["offer"]["amount"] == 20000
    assert "₹20,000" in c.say("yes")["proposal"]["summary"]
    done = c.otp("1234")
    assert done["ok"] and done["reference"] and done["balance"] == 22000
    assert c.otp("1234")["ok"] is False  # it cannot run twice
    assert "₹22,000" in c.say("balance")["reply"]
    assert c.say("fd")["offer"] is None


@pytest.mark.parametrize("lang", ["en", "hinglish", "hi"])
@pytest.mark.parametrize("customer", ["C001", "C002", "C003"])
def test_whole_journey_in_every_language(chat, customer, lang):
    c = chat(customer, lang)
    assert c.say("suggest")["offer"]
    assert c.say("haan")["proposal"]
    assert c.otp("1234")["ok"]


@pytest.mark.parametrize("msg", ["no, don't do it", "no, don’t do it", "I changed my mind", "nahi", "not now", "ok no, cancel", "नहीं", "mat karo"])
def test_refusal_never_stages(chat, msg):
    c = chat()
    c.say("fd")
    r = c.say(msg)
    assert r["proposal"] is None and r["waiting"] is None


@pytest.mark.parametrize("msg", ["yes", "haan", "ok go ahead", "theek hai", "हाँ", "yes please"])
def test_yes_stages(chat, msg):
    c = chat()
    c.say("fd")
    assert c.say(msg)["proposal"]["product_code"] == "FD"


@pytest.mark.parametrize("msg", ["can I change the tenure?", "which book explains this?", "ok but is it risky?"])
def test_a_maybe_is_not_a_yes(chat, msg):
    c = chat()
    c.say("fd")
    assert c.say(msg)["proposal"] is None


# --- Consent gate ---


def test_three_wrong_otps_cancel(chat):
    c = chat()
    c.say("fd"), c.say("yes")
    assert not c.otp("0000")["ok"] and not c.otp("")["ok"]
    assert c.otp("१२३४")["waiting"] is None
    assert not c.otp("1234")["ok"]


def test_nothing_runs_without_a_staged_action(chat):
    c = chat()
    c.say("fd")
    assert not c.otp("1234")["ok"]


def test_state_cannot_be_forged(client, chat):
    c = chat("C003")
    body, signature = c.last["state"].split(".")
    state = json.loads(base64.urlsafe_b64decode(body))
    state["staged"] = {"product_code": "FD", "amount": 10**9, "years": 2, "id": "X", "tries": 0}
    forged = base64.urlsafe_b64encode(json.dumps(state).encode()).decode() + "." + signature
    for bad in (forged, "", "x", ".", "é.é", body):
        assert client.post("/api/confirm", json={"state": bad, "otp": "1234"}).status_code == 409


def test_state_expires(client, chat, monkeypatch):
    token = chat().last["state"]
    now = session.time.time()
    monkeypatch.setattr(session.time, "time", lambda: now + session.LIFETIME_SECONDS + 1)
    assert client.post("/api/chat", json={"state": token, "message": "hi"}).status_code == 409


def test_unknown_customer_is_404(client):
    assert client.post("/api/session", json={"customer_id": "X"}).status_code == 404
