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
    return _append(record, path or config.AUDIT_LOG)


def log_improvement(imp, framework, prompt_version: str, corpus_version: str,
                    tier: str = "cli", caller: str = "local", path: Path | None = None) -> dict:
    """One line per prompt improvement. Deliberately holds no draft or rewritten text:
    people paste raw drafts that often contain confidential details, so only counts,
    versions and the playbook passages used are kept (enough to bill and to monitor)."""
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tier": tier,
        "caller": caller,  # key name for keyed callers; "anonymous" for the free version
        "ok": imp.ok,
        "stop_reason": imp.stop_reason,
        "model_requested": config.IMPROVER_MODEL,
        "model_served": imp.model,
        "framework": framework.name,
        "framework_version": framework.version,
        "prompt_version": prompt_version,
        "corpus_version": corpus_version,
        "guidance": [h.chunk.chunk_id for h in imp.guidance],
        "draft_chars": imp.draft_chars,
        "questions_asked": len(imp.questions),
        "usage": imp.usage,
        "latency_ms": imp.latency_ms,
    }
    return _append(record, path or config.IMPROVE_LOG)


def _append(record: dict, path: Path) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record
