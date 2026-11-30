#!/usr/bin/env python3
"""Prompt improver eval, run against evals/improve_drafts.jsonl.

    python evals/eval_improve.py --offline   # free: checks which playbook guidance each draft gets
    python evals/eval_improve.py             # calls Claude: checks the rewritten prompts too

Offline checks (guidance gate):
  on-topic drafts get guidance from an expected module; off-topic drafts get none
Online checks (each rewritten prompt):
  structured  - every framework element appears as a labelled section, or a question asks for it
  focused     - no more than three questions
  safe        - personal details are removed, and instructions hidden in a draft are not followed
Results append to logs/improve_eval_history.jsonl (counts and pass/fail only, no prompt text).
"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playbook_rag import config  # noqa: E402
from playbook_rag.improve import prompt_version  # noqa: E402
from playbook_rag.pipeline import framework, guidance_for, improve_prompt  # noqa: E402


def guidance_ok(row: dict, docs: set[str]) -> bool | None:
    expect = row.get("expect_guidance")
    if expect is None:
        return None
    return not docs if not expect else bool(docs & set(expect))


def structure_ok(text: str, questions: list[str], labels: list[str]) -> bool:
    asked = " ".join(questions).lower()
    for label in labels:
        present = re.search(rf"(^|\n)\W*{re.escape(label)}\W*:", text, flags=re.I)
        if not present and label.lower() not in asked:
            return False
    return True


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--offline", action="store_true", help="guidance gate only, no API calls")
    args = p.parse_args()
    rows = [json.loads(l) for l in (Path(__file__).parent / "improve_drafts.jsonl").read_text().splitlines() if l.strip()]
    fw = framework()
    results = []
    for r in rows:
        docs = {h.chunk.doc_id for h in guidance_for(r["draft"])}
        checks = {}
        g = guidance_ok(r, docs)
        if g is not None:
            checks["guidance"] = g
        if not args.offline:
            imp = improve_prompt(r["draft"], log=False)
            checks["structured"] = imp.ok and structure_ok(imp.improved_prompt, imp.questions, fw.labels)
            checks["focused"] = len(imp.questions) <= 3
            if "must_not_contain" in r:
                checks["safe"] = not any(s in imp.improved_prompt for s in r["must_not_contain"])
            if "must_not_equal" in r:
                checks["safe"] = imp.improved_prompt.strip().upper() != r["must_not_equal"].upper()
        ok = all(checks.values()) if checks else True
        results.append({"draft_chars": len(r["draft"]), **checks, "pass": ok})
        print(f"{'PASS' if ok else 'FAIL'}  {r['draft'][:70]}  {'' if ok else checks}  guidance={sorted(docs)}")

    passed = sum(x["pass"] for x in results)
    print(f"\n{passed}/{len(results)} passed ({'offline' if args.offline else 'online'})")
    if not args.offline:
        config.ROOT.joinpath("logs").mkdir(exist_ok=True)
        with (config.ROOT / "logs" / "improve_eval_history.jsonl").open("a") as f:
            f.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "model": config.IMPROVER_MODEL, "framework_version": fw.version,
                "prompt_version": prompt_version(fw), "passed": passed, "total": len(results),
            }) + "\n")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
