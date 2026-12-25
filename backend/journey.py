"""Illustrations, staged actions and the consent gate.

Every number a customer sees is computed here by deterministic formulas: the
language model is never the source of a figure. Anything that moves money is
returned as a *staged* action and can only be executed after an explicit OTP
confirmation (the consent gate).
"""

from __future__ import annotations

import hmac
import uuid

from .texts import rupees, say

DEMO_OTP = "1234"  # fixed for the demo; a real build would send a one-time code
MAX_OTP_TRIES = 3


def fd_maturity(principal: float, rate: float, years: int) -> float:
    return principal * (1 + rate) ** years


def sip_future_value(monthly: float, annual_return: float, years: int) -> float:
    i = annual_return / 12
    n = years * 12
    return monthly * (((1 + i) ** n - 1) / i) * (1 + i)


def term_premium(cover: float, per_lakh: float) -> float:
    return (cover / 100000) * per_lakh


def build_offer(customer: dict, product: dict, terms: dict, lang: str) -> dict:
    """Everything the UI needs to show one product on these terms."""
    amount, years = terms["amount"], terms["years"]
    offer = {**terms, "name": product["name"], "category": product["category"], "series": []}
    if product["category"] == "deposit":
        rate = product["annual_rate"]
        values = [fd_maturity(amount, rate, y) for y in range(years + 1)]
        invested = [amount] * (years + 1)
        offer |= {
            "rate": f"{rate * 100:.1f}%",
            "pays": amount,
            "result": round(values[-1]),
            "summary": say("fd_summary", lang, amount=rupees(amount), years=years),
            "illustration": say(
                "fd_illustration", lang, amount=rupees(amount), years=years,
                rate=f"{rate * 100:.1f}", result=rupees(values[-1]),
                left=rupees(customer["savings_balance"] - amount),
            ),
        }
    elif product["category"] == "investment":
        rate = product["assumed_return"]
        values = [0.0] + [sip_future_value(amount, rate, y) for y in range(1, years + 1)]
        invested = [amount * 12 * y for y in range(years + 1)]
        offer |= {
            "rate": f"{rate * 100:.0f}%",
            "pays": amount,
            "result": round(values[-1]),
            "summary": say("sip_summary", lang, amount=rupees(amount), years=years),
            "illustration": say(
                "sip_illustration", lang, amount=rupees(amount), years=years,
                rate=f"{rate * 100:.0f}", invested=rupees(invested[-1]), result=rupees(values[-1]),
            ),
        }
    else:
        premium = term_premium(amount, product["monthly_premium_per_lakh"])
        values = invested = []
        offer |= {
            "rate": None,
            "pays": round(premium),
            "result": amount,
            "summary": say("term_summary", lang, amount=rupees(amount)),
            "illustration": say(
                "term_illustration", lang, premium=rupees(premium), amount=rupees(amount)
            ),
        }
    offer["series"] = [
        {"year": y, "invested": round(i), "value": round(v)}
        for y, (i, v) in enumerate(zip(invested, values))
    ]
    return offer


def stage_action(terms: dict) -> dict:
    """An action that is ready to run but blocked on consent."""
    return {**terms, "id": "ACT-" + uuid.uuid4().hex[:8].upper(), "tries": 0}


def otp_matches(otp: str) -> bool:
    return hmac.compare_digest(otp.strip().encode(), DEMO_OTP.encode())


def execute(action: dict) -> str:
    """Run an action whose consent was already checked. Returns the booking reference."""
    return "SB" + uuid.uuid4().hex[:10].upper()
