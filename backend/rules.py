"""Product eligibility + suitability engine.

This is the *source of truth* for what a customer may be offered and on what
terms. The model never invents products or decides suitability: it can only name
a product code, and the answer comes from here. In a real bank this maps onto
the existing, compliant product-rules engine.
"""

from __future__ import annotations

SAFETY_CUSHION = 10_000  # never suggest locking away the customer's last savings
SAFETY_SHARE = 0.3


def with_bookings(customer: dict, booked: list[dict]) -> dict:
    """The customer as they stand after what they set up in this session."""
    c = {**customer, "booked": [b["product_code"] for b in booked]}
    for b in booked:
        if b["product_code"] == "FD":
            c["savings_balance"] -= b["amount"]
        elif b["product_code"] == "SIP":
            c["avg_monthly_surplus"] -= b["amount"]
        elif b["product_code"] == "TERM":
            c["has_term_insurance"] = True
    return c


def is_eligible(customer: dict, product: dict) -> bool:
    e = product.get("eligibility", {})
    if product["code"] in customer.get("booked", []):
        return False
    if "min_savings_balance" in e and customer["savings_balance"] < e["min_savings_balance"]:
        return False
    if "min_monthly_surplus" in e and customer["avg_monthly_surplus"] < e["min_monthly_surplus"]:
        return False
    if "min_age" in e and customer["age"] < e["min_age"]:
        return False
    if "max_age" in e and customer["age"] > e["max_age"]:
        return False
    if e.get("requires_no_existing_term") and customer.get("has_term_insurance"):
        return False
    return True


def eligible_products(customer: dict, products: dict) -> list[dict]:
    return [p for p in products.values() if is_eligible(customer, p)]


def _opportunity_score(customer: dict, product: dict) -> float:
    """Rough ranking of how much value this product unlocks for this customer.

    Deposits score on idle lump-sum, investments on annual surplus, insurance
    on the protection gap. Deterministic and explainable on purpose.
    """
    cat = product["category"]
    if cat == "deposit":
        return float(customer["savings_balance"])
    if cat == "investment":
        return float(customer["avg_monthly_surplus"]) * 12
    if cat == "insurance":
        return 30000.0  # a fixed "importance" weight for having any cover at all
    return 0.0


# tie-break order so the pick is stable and sensible
_CATEGORY_ORDER = {"deposit": 0, "investment": 1, "insurance": 2}


def next_best_action(customer: dict, products: dict) -> dict | None:
    eligible = eligible_products(customer, products)
    if not eligible:
        return None
    eligible.sort(
        key=lambda p: (-_opportunity_score(customer, p), _CATEGORY_ORDER.get(p["category"], 9))
    )
    return eligible[0]


def amount_range(customer: dict, product: dict) -> tuple[int, int]:
    """The smallest and largest amount this customer may choose."""
    high = product["max_amount"]
    if product["category"] == "deposit":
        high = min(high, customer["savings_balance"])
    elif product["category"] == "investment":
        high = min(high, customer["avg_monthly_surplus"])
    return product["min_amount"], int(high)


def suggested_amount(customer: dict, product: dict) -> int:
    """A deliberately modest starting point; the customer can change it."""
    low, high = amount_range(customer, product)
    if product["category"] == "deposit":
        balance = customer["savings_balance"]
        spare = balance - max(SAFETY_CUSHION, balance * SAFETY_SHARE)
        amount = int(spare // 1000) * 1000
    elif product["category"] == "investment":
        amount = round(customer["avg_monthly_surplus"] * 0.15 / 100) * 100
    else:
        amount = product["default_cover"]
    return max(low, min(high, amount))


def settle_terms(
    customer: dict, product: dict, amount: float | None = None, years: float | None = None
) -> tuple[dict, bool]:
    """The terms on offer, and whether a requested value had to be moved into range."""
    low, high = amount_range(customer, product)
    chosen = suggested_amount(customer, product) if amount is None else int(max(low, min(high, amount)))
    adjusted = amount is not None and chosen != amount
    terms = {"product_code": product["code"], "amount": chosen, "years": None}
    if "default_tenure_years" in product:
        wanted = product["default_tenure_years"] if years is None else years
        terms["years"] = int(max(product["min_years"], min(product["max_years"], wanted)))
        adjusted = adjusted or (years is not None and terms["years"] != years)
    return terms, adjusted
