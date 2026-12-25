"""FastAPI app: serves the chat UI and the Saathi API.

Local:   uvicorn backend.app:app --reload --env-file .env   → http://localhost:8000
Vercel:  detected as a FastAPI app via pyproject.toml ([tool.vercel] entrypoint).
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints

from . import agent, session
from .limits import Visitor, ai_available, identify, too_many_requests
from .security import SecurityMiddleware
from .store import Store

# No interactive docs: they need third-party scripts and tell visitors nothing useful.
app = FastAPI(title="Saathi", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(SecurityMiddleware)
store = Store()

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=FRONTEND / "static"), name="static")

Lang = Literal["en", "hinglish", "hi"]


class SessionIn(BaseModel):
    customer_id: str = Field(max_length=20)
    lang: Lang | None = None


class Said(BaseModel):
    role: Literal["customer", "saathi"]
    text: str = Field(max_length=700)


class ChatIn(BaseModel):
    state: str = Field(max_length=4000)
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    history: list[Said] = Field(default=[], max_length=6)
    lang: Lang = "en"


class ConfirmIn(BaseModel):
    state: str = Field(max_length=4000)
    otp: str = Field(max_length=10)
    lang: Lang = "en"


def visitor(who: Annotated[Visitor, Depends(identify)]) -> Visitor:
    if too_many_requests(who):
        raise HTTPException(429, "Too many requests. Please wait a minute.", {"Retry-After": "60"})
    return who


Who = Annotated[Visitor, Depends(visitor)]


def _state(token: str) -> dict:
    try:
        return session.load(token)
    except session.BadState:
        raise HTTPException(409, "This conversation has expired.") from None


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/customers")
def customers(who: Who) -> dict:
    fields = ("id", "name", "language", "occupation", "savings_balance")
    return {
        "ai": ai_available(),
        "customers": [{f: c[f] for f in fields} for c in store.customers.values()],
    }


@app.post("/api/session")
def start(body: SessionIn, who: Who) -> dict:
    try:
        customer = store.customer(body.customer_id)
    except KeyError:
        raise HTTPException(404, "unknown customer") from None
    return agent.greeting(store, body.customer_id, body.lang or customer["language"])


@app.post("/api/chat")
def chat(body: ChatIn, who: Who) -> dict:
    history = [said.model_dump() for said in body.history]
    return agent.handle(store, who, _state(body.state), body.message, history, body.lang)


@app.post("/api/confirm")
def confirm(body: ConfirmIn, who: Who) -> dict:
    return agent.confirm(store, _state(body.state), body.otp, body.lang)
