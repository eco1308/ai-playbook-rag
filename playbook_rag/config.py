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
