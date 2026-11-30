"""All tunable settings in one place. Override any of them with environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Generation
MODEL = os.getenv("PLAYBOOK_MODEL", "claude-opus-5-5")
EFFORT = os.getenv("PLAYBOOK_EFFORT", "medium")  # low | medium | high | xhigh | max
MAX_TOKENS = int(os.getenv("PLAYBOOK_MAX_TOKENS", "4000"))

# Retrieval
CORPUS_DIR = Path(os.getenv("PLAYBOOK_CORPUS_DIR", ROOT / "playbook"))
TOP_K = int(os.getenv("PLAYBOOK_TOP_K", "6"))
# Evidence gate: below these, the question is treated as out of scope and Claude is never called.
MIN_SCORE = float(os.getenv("PLAYBOOK_MIN_SCORE", "2.0"))  # BM25 score of the best passage
MIN_COVERAGE = float(os.getenv("PLAYBOOK_MIN_COVERAGE", "0.4"))  # share of question terms found

# Audit
AUDIT_LOG = Path(os.getenv("PLAYBOOK_AUDIT_LOG", ROOT / "logs" / "audit.jsonl"))

# Prompt improver
FRAMEWORK_FILE = Path(os.getenv("PLAYBOOK_FRAMEWORK_FILE", ROOT / "framework" / "prompt-framework.md"))
# Rewriting needs less reasoning than answering, so a cheaper model is the default.
IMPROVER_MODEL = os.getenv("PLAYBOOK_IMPROVER_MODEL", "claude-sonnet-5-5")
IMPROVER_MAX_TOKENS = int(os.getenv("PLAYBOOK_IMPROVER_MAX_TOKENS", "2000"))
IMPROVER_TOP_K = int(os.getenv("PLAYBOOK_IMPROVER_TOP_K", "3"))  # playbook passages folded in
# Guidance gate for drafts: a passage is folded in only if it scores this well and shares
# this many topic words with the draft. Tuned on the drafts in evals/improve_drafts.jsonl.
IMPROVER_MIN_SCORE = float(os.getenv("PLAYBOOK_IMPROVER_MIN_SCORE", "5.0"))
IMPROVER_MIN_TERMS = int(os.getenv("PLAYBOOK_IMPROVER_MIN_TERMS", "2"))
MAX_DRAFT_CHARS = int(os.getenv("PLAYBOOK_MAX_DRAFT_CHARS", "4000"))
# The improver logs counts and versions only, never the draft or the rewritten prompt.
IMPROVE_LOG = Path(os.getenv("PLAYBOOK_IMPROVE_LOG", ROOT / "logs" / "improve.jsonl"))

# Web service: access keys and usage limits
KEYS_FILE = Path(os.getenv("PLAYBOOK_KEYS_FILE", ROOT / "keys.json"))  # git-ignored; hashed keys only
FREE_PER_DAY = int(os.getenv("PLAYBOOK_FREE_PER_DAY", "5"))  # per visitor, no key
FREE_GLOBAL_PER_DAY = int(os.getenv("PLAYBOOK_FREE_GLOBAL_PER_DAY", "200"))  # cost cap across all visitors
WORKSHOP_PER_DAY = int(os.getenv("PLAYBOOK_WORKSHOP_PER_DAY", "50"))  # per workshop key
CLIENT_PER_DAY = int(os.getenv("PLAYBOOK_CLIENT_PER_DAY", "300"))  # per client key, improve + ask
CTA_URL = os.getenv("PLAYBOOK_CTA_URL", "")  # e.g. your workshop booking page
CTA_TEXT = os.getenv("PLAYBOOK_CTA_TEXT", "Book an AI leadership workshop")
