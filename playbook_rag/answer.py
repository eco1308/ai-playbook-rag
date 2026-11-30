"""Ask Claude to answer from the retrieved passages, with citations.

Each retrieved passage is sent as its own `document` block with citations
enabled, so every claim in the answer points back to the exact text it used.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import anthropic

from . import config
from .retrieve import Hit, in_scope

SYSTEM_PROMPT = """You are an AI transformation adviser. You answer questions from business leaders \
using only the playbook passages provided in this conversation.

How to answer:
- Ground every statement in the passages, and cite them. Do not add facts, statistics, \
frameworks or regulations that the passages do not contain.
- If the passages do not cover the question, say so plainly and suggest which part of the \
lifecycle is closest. A short honest gap is better than a confident guess.
- Apply the guidance to the leader's situation: say what to do next, in order, not just what \
the playbook says.
- Where the question touches deployment, KPIs or decisions about people, mention the ongoing \
governance that applies (monitoring, human oversight, review cadence), because governance in \
this playbook is continuous, not a one-off sign-off.
- Write in plain British English for a non-technical reader. Keep it under about 300 words \
unless the question needs more."""

OUT_OF_SCOPE = (
    "The playbook doesn't cover that, so I won't guess. It covers running an AI initiative "
    "end to end: strategy, finding and prioritising use cases, readiness, governance, pilots, "
    "deployment, adoption, scaling, and ongoing monitoring."
)


@dataclass
class Citation:
    chunk_id: str
    label: str
    cited_text: str


@dataclass
class Answer:
    question: str
    text: str
    citations: list[Citation] = field(default_factory=list)
    hits: list[Hit] = field(default_factory=list)
    model: str | None = None
    answered: bool = True  # False when declined as out of scope or refused
    stop_reason: str | None = None
    usage: dict = field(default_factory=dict)
    latency_ms: int = 0
    request_id: str | None = None


def build_request(question: str, hits: list[Hit]) -> dict:
    """The Messages API request. Kept separate so tests can check it without calling the API."""
    documents = [
        {
            "type": "document",
            "source": {"type": "text", "media_type": "text/plain", "data": h.chunk.text},
            "title": h.chunk.label,
            "context": f"Passage id: {h.chunk.chunk_id}",
            "citations": {"enabled": True},
        }
        for h in hits
    ]
    return {
        "model": config.MODEL,
        "max_tokens": config.MAX_TOKENS,
        "system": SYSTEM_PROMPT,
        "output_config": {"effort": config.EFFORT},
        # If the model declines on policy grounds, the API retries on its default fallback model.
        "betas": ["server-side-fallback-2026-07-01"],
        "fallbacks": "default",
        "messages": [
            {"role": "user", "content": [*documents, {"type": "text", "text": question}]}
        ],
    }


def answer(question: str, hits: list[Hit], client: anthropic.Anthropic | None = None) -> Answer:
    # Governance guardrail: no evidence, no answer. The model is never asked to improvise.
    if not in_scope(question, hits, config.MIN_SCORE, config.MIN_COVERAGE):
        return Answer(question, OUT_OF_SCOPE, hits=hits, answered=False, stop_reason="out_of_scope")

    client = client or anthropic.Anthropic()
    t0 = time.monotonic()
    resp = client.beta.messages.create(**build_request(question, hits))
    latency_ms = int((time.monotonic() - t0) * 1000)

    usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
    base = dict(question=question, hits=hits, model=resp.model, stop_reason=resp.stop_reason,
                usage=usage, latency_ms=latency_ms, request_id=getattr(resp, "_request_id", None))

    if resp.stop_reason == "refusal":
        return Answer(text="The model declined to answer this question.", answered=False, **base)

    parts: list[str] = []
    citations: list[Citation] = []
    seen: set[str] = set()
    for block in resp.content:
        if block.type != "text":
            continue
        parts.append(block.text)
        markers: list[int] = []
        for c in block.citations or []:
            idx = getattr(c, "document_index", None)
            if idx is None or idx >= len(hits):
                continue
            chunk = hits[idx].chunk
            if chunk.chunk_id not in seen:
                seen.add(chunk.chunk_id)
                citations.append(Citation(chunk.chunk_id, chunk.label, c.cited_text))
            n = next(i for i, x in enumerate(citations, 1) if x.chunk_id == chunk.chunk_id)
            if n not in markers:
                markers.append(n)
        if markers:
            parts.append("".join(f"[{n}]" for n in markers))
    return Answer(text="".join(parts).strip(), citations=citations, **base)
