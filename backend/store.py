"""Mock bank data (read-only), loaded from JSON.

In a real deployment these reads go to the bank's systems.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load(name: str) -> Any:
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


class Store:
    def __init__(self) -> None:
        self.customers = {c["id"]: c for c in _load("customers.json")}
        self.products = {p["code"]: p for p in _load("products.json")}

    def customer(self, cid: str) -> dict:
        if cid not in self.customers:
            raise KeyError(f"unknown customer {cid}")
        return self.customers[cid]

    def product(self, code: str) -> dict | None:
        return self.products.get(code)
