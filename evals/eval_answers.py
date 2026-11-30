#!/usr/bin/env python3
"""End-to-end answer eval. Calls Claude, so it needs ANTHROPIC_API_KEY and costs a little.

For every golden question it checks three things the playbook asks of any
question-answering system (Module 6 and the continuous-governance guide):
  1. grounded   - in-scope answers cite at least one passage
  2. on-source  - at least one citation comes from an expected playbook section
  3. honest     - out-of-scope questions are declined rather than answered
Run it after any change to the model, prompt or playbook content, and compare with the last run.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playbook_rag import config  # noqa: E402
from playbook_rag.audit import PROMPT_VERSION  # noqa: E402
from playbook_rag.corpus import corpus_version  # noqa: E402
from playbook_rag.pipeline import ask  # noqa: E402


def main() -> int:
    rows = [json.loads(l) for l in (Path(__file__).parent / "golden.jsonl").read_text().splitlines() if l.strip()]
    results = []
    for r in rows:
        ans = ask(r["q"])
        cited_docs = {c.chunk_id.split("#")[0] for c in ans.citations}
        if r.get("out_of_scope"):
            checks = {"honest": not ans.answered}
        else:
            checks = {
                "grounded": ans.answered and bool(ans.citations),
                "on_source": bool(cited_docs & set(r["expect"])),
            }
        ok = all(checks.values())
        results.append({"q": r["q"], **checks, "pass": ok})
        print(f"{'PASS' if ok else 'FAIL'}  {r['q']}  {'' if ok else checks}")

    rate = sum(x["pass"] for x in results) / len(results)
    summary = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": config.MODEL, "effort": config.EFFORT,
        "prompt_version": PROMPT_VERSION, "corpus_version": corpus_version(config.CORPUS_DIR),
        "pass_rate": round(rate, 3), "n": len(results),
    }
    out = config.ROOT / "logs" / "eval_history.jsonl"
    out.parent.mkdir(exist_ok=True)
    with out.open("a") as f:
        f.write(json.dumps(summary) + "\n")
    print(f"\npass rate: {rate:.0%}  (appended to {out.relative_to(config.ROOT)})")
    return 0 if rate >= 0.9 else 1


if __name__ == "__main__":
    sys.exit(main())
