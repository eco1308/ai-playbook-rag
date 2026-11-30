"""Append-only audit log: one JSON line per question.

Model version, prompt version and knowledge-base version are logged together
with every answer, so any answer can be explained and reproduced later.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import config
from .answer import SYSTEM_PROMPT, Answer

PROMPT_VERSION = hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest()[:12]


def log_answer(ans: Answer, corpus_version: str, path: Path | None = None) -> dict:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question": ans.question,
        "answered": ans.answered,
        "stop_reason": ans.stop_reason,
        "model_requested": config.MODEL,
        "model_served": ans.model,
        "effort": config.EFFORT,
        "prompt_version": PROMPT_VERSION,
        "corpus_version": corpus_version,
        "retrieved": [{"id": h.chunk.chunk_id, "score": round(h.score, 2)} for h in ans.hits],
        "cited": [c.chunk_id for c in ans.citations],
        "usage": ans.usage,
        "latency_ms": ans.latency_ms,
        "request_id": ans.request_id,
    }
    path = path or config.AUDIT_LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record
