#!/usr/bin/env python3
"""Improve a rough prompt with the playbook's prompt framework.

    python improve.py "write something for the board about AI in customer service"
    python improve.py --guidance-only "draft a risk register for our chatbot pilot"   # no API key needed
    python improve.py --framework                                                      # show the framework
"""
import argparse
import sys

from playbook_rag.pipeline import framework, guidance_for, improve_prompt


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("draft", nargs="*")
    p.add_argument("--guidance-only", action="store_true", help="show which playbook passages would be folded in")
    p.add_argument("--framework", action="store_true", help="show the framework the improver applies")
    args = p.parse_args()

    if args.framework:
        fw = framework()
        print(f"{fw.name}  (version {fw.version}, status: {fw.meta.get('status', 'live')})\n")
        for e in fw.elements:
            print(f"  {e.label}: {e.description}")
        return 0

    draft = " ".join(args.draft)
    if not draft:
        p.error("give a draft prompt to improve")

    if args.guidance_only:
        hits = guidance_for(draft)
        print("\n".join(f"{h.score:6.2f}  {h.chunk.chunk_id}  ({h.chunk.label})" for h in hits)
              or "(no playbook guidance matches: the framework alone would be applied)")
        return 0

    imp = improve_prompt(draft)
    print(imp.improved_prompt)
    if imp.questions:
        print("\nAnswer these to make it sharper:")
        print("\n".join(f"  - {q}" for q in imp.questions))
    if imp.changes:
        print("\nWhat changed:")
        print("\n".join(f"  - {c}" for c in imp.changes))
    if imp.guidance:
        print("\nBuilt with playbook guidance from:")
        print("\n".join(f"  - {h.chunk.label}" for h in imp.guidance))
    print(f"\n(model: {imp.model} · your draft was not stored)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
