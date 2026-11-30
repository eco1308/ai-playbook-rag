"""Who may use the web service, and how much.

Three tiers, one service:
  free      no key; a few improvements a day per visitor, plus a daily cap across
            everyone so a lead magnet can never run up an unbounded bill
  workshop  a key handed out after a workshop, usually with an expiry date
  client    a key that comes with playbook API access: prompt improver and Q&A

Keys are stored only as SHA-256 hashes in a JSON file that is never committed,
so a leaked file does not expose working keys.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import config

TIERS = ("free", "workshop", "client")
DAY = 24 * 60 * 60


@dataclass
class Caller:
    name: str
    tier: str

    @property
    def can_ask(self) -> bool:
        return self.tier == "client"

    def daily_limit(self) -> int:
        return {"free": config.FREE_PER_DAY, "workshop": config.WORKSHOP_PER_DAY,
                "client": config.CLIENT_PER_DAY}[self.tier]


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def new_key(tier: str) -> str:
    return f"pb_{tier[:3]}_{secrets.token_urlsafe(24)}"


def load_keys(path: Path | None = None) -> dict:
    path = Path(path or config.KEYS_FILE)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def identify(api_key: str | None, keys: dict, today: date | None = None) -> Caller | None:
    """Caller for a key; a free caller when there is no key; None when the key is invalid or expired."""
    if not api_key:
        return Caller("anonymous", "free")
    entry = keys.get(hash_key(api_key.strip()))
    if not entry or not entry.get("active", True) or entry.get("tier") not in TIERS[1:]:
        return None
    expires = entry.get("expires")
    if expires and (today or date.today()) > date.fromisoformat(expires):
        return None
    return Caller(entry["name"], entry["tier"])


class RateLimiter:
    """In-memory sliding-window counter. Resets when the service restarts, which is why
    the provider's own spending limit stays the real safety net for cost."""

    def __init__(self):
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, bucket: str, limit: int, window_s: int = DAY, now: float | None = None) -> tuple[bool, int]:
        """Record one use if under the limit. Returns (allowed, remaining)."""
        now = time.time() if now is None else now
        with self._lock:
            q = self._hits[bucket]
            while q and q[0] <= now - window_s:
                q.popleft()
            if len(q) >= limit:
                return False, 0
            q.append(now)
            return True, limit - len(q)

    def refund(self, bucket: str) -> None:
        """Give a use back, e.g. when the request failed before reaching the model."""
        with self._lock:
            if self._hits[bucket]:
                self._hits[bucket].pop()
