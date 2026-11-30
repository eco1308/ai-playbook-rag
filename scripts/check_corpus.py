#!/usr/bin/env python3
"""Knowledge-base governance check, run in CI on every change and on a weekly schedule.

Every playbook file carries an owner, a last-reviewed date and a review interval
in its front matter, like an entry in an AI register. This check fails when a
file is missing that metadata or is overdue for review, so stale guidance
can't sit in the knowledge base unnoticed.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playbook_rag import config  # noqa: E402
from playbook_rag.corpus import chunk_doc, corpus_version, load_docs  # noqa: E402

REQUIRED = ("title", "owner", "last_reviewed", "review_every_days")


def main(today: date | None = None) -> int:
    today = today or date.today()
    problems = []
    docs = load_docs(config.CORPUS_DIR)
    # The prompt framework is governed content too: same owner and review-date rules.
    framework_docs = [d for d in load_docs(config.FRAMEWORK_FILE.parent) if d.path == config.FRAMEWORK_FILE]
    for d in framework_docs:
        if d.meta.get("status") == "placeholder":
            print(f"NOTE     {d.path.name}: still the placeholder framework; replace it with your own")
    for d in docs + framework_docs:
        missing = [k for k in REQUIRED if k not in d.meta]
        if missing:
            problems.append(f"{d.path.name}: missing {', '.join(missing)}")
            continue
        due = d.last_reviewed + timedelta(days=d.review_every_days)
        status = "OVERDUE" if due < today else "ok"
        print(f"{status:8} {d.path.name:40} owner={d.meta['owner']:16} next review {due}")
        if due < today:
            problems.append(f"{d.path.name}: review was due {due}")
        if not chunk_doc(d):
            problems.append(f"{d.path.name}: no content")
    print(f"\n{len(docs)} documents + {len(framework_docs)} framework, corpus version {corpus_version(config.CORPUS_DIR)}")
    for p in problems:
        print(f"PROBLEM  {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
