"""The orchestrator.

Turns a message into a reply and, when appropriate, a staged action. It reads
short messages itself (nlu.py) and asks Gemini about the rest (llm.py). It does
not decide products (rules.py), invent numbers (journey.py) or keep state
(session.py). Each reply lists the steps behind it, for the audit trail.
"""

from __future__ import annotations

import logging

from . import journey, llm, nlu, rules, session
from .limits import LimitReached, Visitor, ai_available
from .nlu import Understanding
from .store import Store
from .texts import rupees, say

log = logging.getLogger("saathi")


class Turn:
    """One reply being put together."""

    def __init__(self, store: Store, state: dict, lang: str) -> None:
        self.store, self.state, self.lang = store, state, lang
        self.customer = rules.with_bookings(store.customer(state["customer"]), state["booked"])
        self.name = self.customer["name"].split()[0]
        self.steps: list[dict] = []
        self.out: dict = {}

    def step(self, by: str, detail: str) -> None:
        self.steps.append({"by": by, "detail": detail})

    def say(self, key: str, **values: object) -> str:
        return say(key, self.lang, **values)

    def reply(self, text: str, **extra: object) -> dict:
        return {
            "reply": text,
            "offer": None,
            "proposal": None,
            "steps": self.steps,
            "balance": self.customer["savings_balance"],
            "waiting": "otp" if self.state["staged"] else "answer" if self.state["pending"] else None,
            "state": session.dump(self.state),
            **self.out,
            **extra,
        }

    def offer(self, product: dict, amount: float | None = None, years: float | None = None,
              prefix: str = "") -> dict:
        """Explain a product with grounded figures and offer to set it up."""
        terms, adjusted = rules.settle_terms(self.customer, product, amount, years)
        offer = journey.build_offer(self.customer, product, terms, self.lang)
        self.state |= {"pending": terms, "staged": None}
        self.step("calculator", offer["summary"])
        parts = [prefix or product["one_liner"][self.lang]]
        if adjusted:
            low, high = rules.amount_range(self.customer, product)
            span = ""
            if terms["years"]:
                span = self.say("adjusted_years", low=product["min_years"], high=product["max_years"])
            parts = [self.say("adjusted", low=rupees(low), high=rupees(high), years=span)]
            self.step("rules", "Request moved into the allowed range")
        parts.append(self.say("offer_ask_TERM" if product["code"] == "TERM" else "offer_ask"))
        return self.reply(" ".join(parts), offer=offer)

    def recommend(self) -> dict:
        product = rules.next_best_action(self.customer, self.store.products)
        if not product:
            self.step("rules", "No eligible product left")
            return self.reply(self.say("nothing_left"))
        self.step("rules", f"Best fit among eligible products: {product['name']}")
        return self.offer(product)

    def show(self, code: str, amount: float | None, years: float | None) -> dict:
        product = self.store.product(code)
        if rules.is_eligible(self.customer, product):
            self.step("rules", f"{product['name']}: eligible")
            return self.offer(product, amount, years)
        self.state |= {"pending": None, "staged": None}
        has_it = code in self.customer["booked"] or (code == "TERM" and self.customer["has_term_insurance"])
        self.step("rules", f"{product['name']}: {'already held' if has_it else 'not eligible'}")
        return self.reply(self.say("already" if has_it else "ineligible", product=product["name"]))

    def facts(self) -> dict:
        """All the model gets to know. Mock data only."""
        products = []
        for p in self.store.products.values():
            entry = {"code": p["code"], "name": p["name"], "about": p["facts"],
                     "available_to_customer": rules.is_eligible(self.customer, p)}
            if entry["available_to_customer"]:
                terms, _ = rules.settle_terms(self.customer, p)
                entry["example"] = journey.build_offer(self.customer, p, terms, "en")["illustration"]
            products.append(entry)
        facts = {"savings_balance": rupees(self.customer["savings_balance"]), "products": products}
        open_terms = self.state["staged"] or self.state["pending"]
        if open_terms:
            product = self.store.product(open_terms["product_code"])
            offer = journey.build_offer(self.customer, product, open_terms, "en")
            facts["open_offer"] = f"{offer['summary']}. {offer['illustration']}"
        return facts


def greeting(store: Store, customer_id: str, lang: str) -> dict:
    """Open the conversation with the most useful thing noticed in the account."""
    turn = Turn(store, session.new_state(customer_id), lang)
    product = rules.next_best_action(turn.customer, store.products)
    turn.step("rules", f"Noticed an opportunity: {product['name']}" if product else "Nothing to suggest")
    key = f"nudge_{product['code']}" if product else "greet"
    return turn.reply(turn.say(
        key, name=turn.name, balance=rupees(turn.customer["savings_balance"]),
        surplus=rupees(turn.customer["avg_monthly_surplus"])))


def _read(turn: Turn, visitor: Visitor, message: str, history: list[dict]) -> Understanding:
    guess = nlu.parse(message, waiting=bool(turn.state["pending"] or turn.state["staged"]))
    if guess.sure:
        turn.step("parser", f"Understood as: {guess.intent}")
        return guess
    if not ai_available():
        turn.step("parser", f"Best guess: {guess.intent}")
        return guess
    facts = turn.facts()
    try:
        meaning = llm.understand(visitor, message, history, facts, turn.lang)
    except (LimitReached, llm.ModelError) as e:
        log.warning("Basic mode: %s", e)
        turn.out["notice"] = turn.say("limited")
        turn.step("parser", f"Gemini not used, best guess: {guess.intent}")
        return guess
    turn.step("gemini", f"Understood as: {meaning.intent}")
    if meaning.intent == "confirm" and nlu.refuses(message):
        turn.step("rules", "The message contains a refusal, so it does not count as a yes")
        meaning.intent = "decline"
    if meaning.intent == "question" and not llm.trustworthy(meaning.answer, facts):
        turn.step("rules", "Gemini's answer was dropped: it had a figure or link we did not supply")
        meaning.answer = ""
    return meaning


def handle(store: Store, visitor: Visitor, state: dict, message: str, history: list[dict], lang: str) -> dict:
    turn = Turn(store, state, lang)
    m = _read(turn, visitor, message, history)
    pending, staged = state["pending"], state["staged"]
    open_terms = staged or pending

    # A refusal always wins over a yes.
    if m.intent == "decline":
        if open_terms:
            turn.step("consent", "Customer said no: nothing was set up")
        state |= {"pending": None, "staged": None}
        return turn.reply(turn.say("declined"))

    if m.intent == "confirm":
        if staged:
            return turn.reply(turn.say("use_card"))
        if pending:
            # The rules run again: the terms may have become impossible meanwhile.
            product = store.product(pending["product_code"])
            if not rules.is_eligible(turn.customer, product):
                return turn.show(product["code"], None, None)
            terms, _ = rules.settle_terms(turn.customer, product, pending["amount"], pending["years"])
            offer = journey.build_offer(turn.customer, product, terms, lang)
            state |= {"pending": None, "staged": journey.stage_action(terms)}
            turn.step("consent", f"Waiting for the OTP: {offer['summary']}")
            return turn.reply(turn.say("staged"), proposal={
                **offer, "id": state["staged"]["id"], "otp_hint": journey.DEMO_OTP})
        return turn.recommend()

    if m.intent == "adjust" and open_terms and (m.amount or m.years):
        code = open_terms["product_code"]
        if m.product in (None, code):
            return turn.offer(store.product(code), m.amount or open_terms["amount"],
                              m.years or open_terms["years"], prefix=turn.say("updated"))
        return turn.show(m.product, m.amount, m.years)

    if m.intent == "product" and m.product:
        return turn.show(m.product, m.amount, m.years)

    if m.intent == "balance":
        return turn.reply(turn.say("balance", balance=rupees(turn.customer["savings_balance"])))

    if m.intent in ("recommend", "product"):
        return turn.recommend()

    if m.intent == "question":
        return turn.reply(m.answer or turn.say("no_answer"))

    if m.intent == "offtopic":
        return turn.reply(turn.say("no_answer"))

    if m.intent == "greet":
        return turn.reply(turn.say("greet", name=turn.name))

    return turn.reply(turn.say("unclear"))


def confirm(store: Store, state: dict, otp: str, lang: str) -> dict:
    """Execute the staged action once the OTP matches. The terms come from the signed
    state, and eligibility and amounts are still checked again here."""
    turn = Turn(store, state, lang)
    staged = state["staged"]
    if not staged:
        return turn.reply(turn.say("nothing_staged"), ok=False)
    product = store.product(staged["product_code"])
    terms, moved = rules.settle_terms(turn.customer, product, staged["amount"], staged["years"])
    if moved or not rules.is_eligible(turn.customer, product):
        state["staged"] = None
        turn.step("rules", "No longer allowed on these terms")
        return turn.reply(turn.say("ineligible", product=product["name"]), ok=False)

    if not journey.otp_matches(otp):
        staged["tries"] += 1
        left = journey.MAX_OTP_TRIES - staged["tries"]
        turn.step("consent", f"Wrong OTP for {staged['id']}")
        if left <= 0:
            state["staged"] = None
            turn.step("consent", f"{staged['id']} cancelled")
            return turn.reply(turn.say("otp_locked"), ok=False)
        return turn.reply(turn.say("wrong_otp", left=left), ok=False)

    reference = journey.execute(staged)
    summary = journey.build_offer(turn.customer, product, terms, lang)["summary"]
    state["staged"] = None
    state["booked"].append(terms)
    turn.customer = rules.with_bookings(store.customer(state["customer"]), state["booked"])
    turn.step("consent", f"OTP accepted for {staged['id']}")
    turn.step("bank", f"{summary}, reference {reference}")
    return turn.reply(turn.say("booked", summary=summary), ok=True, reference=reference)
