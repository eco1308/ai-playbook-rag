"""Web service: the prompt improver page plus a small JSON API.

    uvicorn playbook_rag.server:app --reload

Endpoints
  GET  /              the prompt improver page (free, workshop and client use)
  GET  /api/info      framework name and elements, for the page
  POST /api/improve   {"draft": "..."}     optional header X-API-Key
  POST /api/ask       {"question": "..."}  client keys only: cited playbook answers
  GET  /health
"""
from __future__ import annotations

import logging

import anthropic
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import config, pipeline
from .access import Caller, RateLimiter, identify, load_keys
from .improve import validate_draft

app = FastAPI(title="AI Playbook", docs_url="/api/docs", redoc_url=None)
limiter = RateLimiter()
log = logging.getLogger("playbook")
UNAVAILABLE = "The AI service didn't respond. Please try again in a moment."
PAGE = config.ROOT / "web" / "index.html"


def client_factory() -> anthropic.Anthropic:
    """Replaced in tests with a fake client."""
    return anthropic.Anthropic()


class DraftIn(BaseModel):
    draft: str


class QuestionIn(BaseModel):
    question: str


def _caller(api_key: str | None) -> Caller:
    caller = identify(api_key, load_keys())
    if caller is None:
        raise HTTPException(401, "That access key isn't valid or has expired.")
    return caller


def _take_quota(caller: Caller, request: Request) -> tuple[list[str], int]:
    """Count one use against the caller (and, for free use, the global daily cap)."""
    who = request.client.host if request.client else "unknown"
    bucket = f"free:{who}" if caller.tier == "free" else f"{caller.tier}:{caller.name}"
    ok, remaining = limiter.allow(bucket, caller.daily_limit())
    if not ok:
        msg = ("You've used today's free improvements. Come back tomorrow, or ask about a "
               "workshop for an access key." if caller.tier == "free"
               else "This key has reached today's limit. It resets within 24 hours.")
        raise HTTPException(429, msg)
    taken = [bucket]
    if caller.tier == "free":
        ok, _ = limiter.allow("free:global", config.FREE_GLOBAL_PER_DAY)
        if not ok:
            limiter.refund(bucket)
            raise HTTPException(503, "The free version is very busy today. Please try again tomorrow.")
        taken.append("free:global")
    return taken, remaining


def _refund(buckets: list[str]) -> None:
    for b in buckets:
        limiter.refund(b)


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(PAGE)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/info")
def info():
    fw = pipeline.framework()
    return {
        "framework": fw.name,
        "elements": [{"label": e.label, "description": e.description} for e in fw.elements],
        "max_draft_chars": config.MAX_DRAFT_CHARS,
        "free_per_day": config.FREE_PER_DAY,
        "cta_url": config.CTA_URL,
        "cta_text": config.CTA_TEXT,
    }


@app.post("/api/improve")
def improve(body: DraftIn, request: Request, x_api_key: str | None = Header(default=None)):
    caller = _caller(x_api_key)
    try:
        validate_draft(body.draft)
    except ValueError as e:
        raise HTTPException(400, str(e))
    taken, remaining = _take_quota(caller, request)
    try:
        imp = pipeline.improve_prompt(body.draft, client=client_factory(), tier=caller.tier, caller=caller.name)
    except Exception:  # any failure on the model call: give the use back, never show internals
        _refund(taken)
        log.exception("model call failed")
        raise HTTPException(502, UNAVAILABLE)
    return {
        "ok": imp.ok,
        "improved_prompt": imp.improved_prompt,
        "questions": imp.questions,
        "changes": imp.changes,
        "guidance": [h.chunk.label for h in imp.guidance],
        "framework": pipeline.framework().name,
        "tier": caller.tier,
        "remaining_today": remaining,
    }


@app.post("/api/ask")
def ask(body: QuestionIn, request: Request, x_api_key: str | None = Header(default=None)):
    caller = _caller(x_api_key)
    if not caller.can_ask:
        raise HTTPException(403, "Playbook Q&A is included with client access keys.")
    question = (body.question or "").strip()
    if not 3 <= len(question) <= 2000:
        raise HTTPException(400, "Questions must be between 3 and 2,000 characters.")
    taken, remaining = _take_quota(caller, request)
    try:
        ans = pipeline.ask(question, client=client_factory())
    except Exception:  # any failure on the model call: give the use back, never show internals
        _refund(taken)
        log.exception("model call failed")
        raise HTTPException(502, UNAVAILABLE)
    return {
        "answered": ans.answered,
        "answer": ans.text,
        "sources": [{"n": i, "label": c.label, "id": c.chunk_id} for i, c in enumerate(ans.citations, 1)],
        "remaining_today": remaining,
    }
