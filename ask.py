#!/usr/bin/env python3
"""Ask the AI Transformation Playbook a question.

    python ask.py "How do we stop an AI pilot drifting?"
    python ask.py --retrieve-only "What goes in an AI register?"   # no API key needed
"""
import argparse
import sys
import textwrap

from playbook_rag import config
from playbook_rag.pipeline import ask, retrieve
from playbook_rag.retrieve import coverage, in_scope


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("question", nargs="+")
    p.add_argument("--retrieve-only", action="store_true", help="show the passages retrieval finds, without calling Claude")
    args = p.parse_args()
    question = " ".join(args.question)

    if args.retrieve_only:
        hits = retrieve(question)
        if not in_scope(question, hits, config.MIN_SCORE, config.MIN_COVERAGE):
            print(f"(out of scope: Claude would not be called; coverage {coverage(question, hits):.0%})")
        for h in hits:
            print(f"{h.score:6.2f}  {h.chunk.chunk_id}  ({h.chunk.label})")
        return 0

    ans = ask(question)
    print(textwrap.fill(ans.text, 100, replace_whitespace=False) if "\n" not in ans.text else ans.text)
    if ans.citations:
        print("\nSources:")
        for i, c in enumerate(ans.citations, 1):
            print(f"  [{i}] {c.label}  ({c.chunk_id})")
    if ans.model:
        print(f"\n(model: {ans.model} · logged to {config.AUDIT_LOG.relative_to(config.ROOT)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
