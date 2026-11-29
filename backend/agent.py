"""The orchestrator (stateless).

Turns a customer message into a reply and, when appropriate, a staged action.
It plans the conversation and translates jargon; it does not decide products
(rules.py) or invent numbers (journey.py).

State handling: the tiny bit of conversation state — which suggestion is
"pending" a yes/no — is passed in and returned, so the caller (the client) owns
it. This keeps the backend fully stateless and safe on serverless platforms.
Intent detection is a small keyword parser so the demo runs offline; the
natural-language re-voicing is the optional Claude layer in llm.py.
"""

from __future__ import annotations

import re

from . import journey, llm, rules
from .store import Store

CONFIRM = {"yes", "yeah", "ok", "okay", "haan", "han", "karo", "kardo", "sure",
           "go ahead", "do it", "proceed", "set it up", "theek hai", "confirm"}
BALANCE = {"balance", "kitna", "how much", "paisa hai"}
FD_WORDS = {"fd", "fixed deposit", "deposit"}
SIP_WORDS = {"sip", "invest", "mutual", "grow my money", "systematic"}
INS_WORDS = {"insurance", "term", "cover", "family", "suraksha"}
EXPLORE = {"idle", "sitting", "what can i do", "options", "suggest", "kya karu",
           "kya karun", "money", "savings", "extra", "spare"}
GREET = {"hi", "hello", "hey", "namaste", "namaskar"}


DECLINE = {"no", "nope", "nahi", "nahin", "mat", "don't", "dont", "do not", "not now",
           "cancel", "stop", "later", "changed my mind", "never mind"}


def _has(text: str, words: set[str]) -> bool:
    """Whole-word match. Plain substrings would see "han" in "change" and "ok" in "book"."""
    return any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text) for w in words)


def _explain_and_offer(customer: dict, product: dict) -> dict:
    """Explain a product with a grounded illustration and offer to set it up."""
    ill = journey.build_illustration(customer, product)
    base = (
        f"{product['one_liner']} {ill['illustration']} "
        f"Shall I set up your {ill['summary'].lower()}? Just say yes."
    )
    return {"reply": llm.rephrase(base, customer["language"]),
            "proposal": None, "pending": product["code"]}


def handle(store: Store, cid: str, message: str, pending: str | None = None) -> dict:
    customer = store.customer(cid)
    text = message.lower().replace("\u2019", "'").strip()

    # 0) A refusal always wins over a yes: "no, don't do it" must never stage an action.
    if pending and _has(text, DECLINE):
        return {"reply": llm.rephrase(
            "No problem, I haven't set anything up. Ask me whenever you like.",
            customer["language"]), "proposal": None, "pending": None}

    # 1) The customer is confirming a suggestion we already made.
    if _has(text, CONFIRM) and pending:
        product = store.product(pending)
        action = journey.stage_action(customer, product)
        reply = ("Great. Here's exactly what will happen — please confirm with your "
                 "OTP to go ahead. Nothing moves until you do.")
        return {"reply": llm.rephrase(reply, customer["language"]),
                "proposal": action, "pending": None}

    # 2) Balance question.
    if _has(text, BALANCE):
        bal = journey.rupees(customer["savings_balance"])
        return {"reply": llm.rephrase(f"Your savings balance is {bal}.", customer["language"]),
                "proposal": None, "pending": None}

    # 3) A specific product the customer asked about.
    for words, code in ((FD_WORDS, "FD"), (SIP_WORDS, "SIP"), (INS_WORDS, "TERM")):
        if _has(text, words):
            product = store.product(code)
            if product and rules.is_eligible(customer, product):
                return _explain_and_offer(customer, product)
            return {"reply": llm.rephrase(
                f"You're not eligible for {product['name'] if product else 'that'} right now, "
                "but I can suggest something that fits you. Want to see?",
                customer["language"]), "proposal": None, "pending": None}

    # 4) Open exploration → next best action from the rules engine.
    if _has(text, EXPLORE):
        product = rules.next_best_action(customer, store.products)
        if product:
            return _explain_and_offer(customer, product)

    # 5) Greeting / fallback.
    name = customer["name"].split()[0]
    hint = "You can ask me what to do with idle money, or about an FD, SIP or insurance."
    return {"reply": llm.rephrase(f"Namaste {name}! {hint}", customer["language"]),
            "proposal": None, "pending": None}


def confirm(store: Store, cid: str, action: dict | None, otp: str) -> dict:
    """Execute a staged action once the OTP matches.

    The client carries the staged action, so nothing in it is trusted: only the
    product code is read, and eligibility and every amount are derived again here.
    """
    customer = store.customer(cid)
    if not action:
        return {"ok": False, "message": "There's nothing waiting to be confirmed."}
    product = store.product(str(action.get("product_code", "")))
    if not product or not rules.is_eligible(customer, product):
        return {"ok": False, "message": "That product isn't available for this customer."}
    return journey.execute(journey.stage_action(customer, product), otp)
