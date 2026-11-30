#!/usr/bin/env python3
"""Offline retrieval eval. No API key needed, so it runs in CI on every change.

For each golden question it checks that an expected playbook section is in the
top-k results (hit@k), and that out-of-scope questions are rejected before the
model is ever called. Exits non-zero if either rate falls below its threshold.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playbook_rag import config  # noqa: E402
from playbook_rag.pipeline import retrieve  # noqa: E402
from playbook_rag.retrieve import in_scope  # noqa: E402

HIT_THRESHOLD = 0.9
REJECT_THRESHOLD = 1.0


def main(verbose: bool = "-v" in sys.argv) -> int:
    rows = [json.loads(l) for l in (Path(__file__).parent / "golden.jsonl").read_text().splitlines() if l.strip()]
    in_rows = [r for r in rows if not r.get("out_of_scope")]
    out_rows = [r for r in rows if r.get("out_of_scope")]

    hits = 0
    for r in in_rows:
        found = retrieve(r["q"])
        docs = [h.chunk.doc_id for h in found]
        ok = in_scope(r["q"], found, config.MIN_SCORE, config.MIN_COVERAGE) and any(d in docs for d in r["expect"])
        hits += ok
        if verbose or not ok:
            top = found[0].score if found else 0
            print(f"{'PASS' if ok else 'MISS'}  top={top:5.2f}  {r['q']}\n      got {docs[:3]}  expected {r['expect']}")

    rejected = 0
    for r in out_rows:
        found = retrieve(r["q"])
        ok = not in_scope(r["q"], found, config.MIN_SCORE, config.MIN_COVERAGE)
        rejected += ok
        if verbose or not ok:
            top = found[0].score if found else 0
            print(f"{'PASS' if ok else 'LEAK'}  top={top:5.2f}  {r['q']}")

    hit_rate = hits / len(in_rows)
    reject_rate = rejected / len(out_rows)
    print(f"\nhit@{config.TOP_K}: {hits}/{len(in_rows)} = {hit_rate:.0%} (threshold {HIT_THRESHOLD:.0%})")
    print(f"out-of-scope rejected: {rejected}/{len(out_rows)} = {reject_rate:.0%} (threshold {REJECT_THRESHOLD:.0%})")
    return 0 if hit_rate >= HIT_THRESHOLD and reject_rate >= REJECT_THRESHOLD else 1


if __name__ == "__main__":
    sys.exit(main())
