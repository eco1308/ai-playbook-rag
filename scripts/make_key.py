#!/usr/bin/env python3
"""Create, list or switch off access keys for the web service.

    python scripts/make_key.py add "LSE workshop 12 Jan" --tier workshop --days 30
    python scripts/make_key.py add "Acme Ltd" --tier client
    python scripts/make_key.py list
    python scripts/make_key.py off "Acme Ltd"

The key itself is printed once and never stored: keys.json holds only its hash,
the name, tier and expiry. keys.json is git-ignored. On Render, upload it as a
Secret File named keys.json (see README).
"""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playbook_rag import config  # noqa: E402
from playbook_rag.access import hash_key, load_keys, new_key  # noqa: E402


def save(keys: dict) -> None:
    config.KEYS_FILE.write_text(json.dumps(keys, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("--tier", choices=["workshop", "client"], required=True)
    a.add_argument("--days", type=int, help="expire after this many days (recommended for workshop keys)")
    sub.add_parser("list")
    o = sub.add_parser("off")
    o.add_argument("name")
    args = p.parse_args()
    keys = load_keys()

    if args.cmd == "add":
        if any(v["name"] == args.name for v in keys.values()):
            p.error(f"a key named {args.name!r} already exists")
        key = new_key(args.tier)
        keys[hash_key(key)] = {
            "name": args.name, "tier": args.tier, "active": True, "created": date.today().isoformat(),
            "expires": (date.today() + timedelta(days=args.days)).isoformat() if args.days else None,
        }
        save(keys)
        print(f"Key for {args.name} ({args.tier}). Shown once, so store it now:\n\n  {key}\n")
        print(f"Saved to {config.KEYS_FILE}. If the service is live, re-upload this file to Render.")
    elif args.cmd == "list":
        for v in sorted(keys.values(), key=lambda v: v["name"]):
            state = "on " if v.get("active", True) else "off"
            print(f"{state}  {v['tier']:8}  expires {v.get('expires') or 'never':10}  {v['name']}")
    elif args.cmd == "off":
        found = [v for v in keys.values() if v["name"] == args.name]
        if not found:
            p.error(f"no key named {args.name!r}")
        for v in found:
            v["active"] = False
        save(keys)
        print(f"Switched off {args.name}. Re-upload keys.json to Render if the service is live.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
