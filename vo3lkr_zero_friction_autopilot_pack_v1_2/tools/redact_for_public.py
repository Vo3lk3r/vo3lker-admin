#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--policy", default="config/publish_policy.yml")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    policy = yaml.safe_load(Path(args.policy).read_text(encoding="utf-8"))
    pats = policy.get("redaction", {}).get("patterns", [])

    text = Path(args.input).read_text(encoding="utf-8", errors="ignore")
    for p in pats:
        name = p.get("name", "pattern")
        rx = p.get("regex")
        if not rx:
            continue
        text = re.sub(rx, f"[REDACTED:{name}]", text)

    out = args.out or (args.input + ".redacted.txt")
    Path(out).write_text(text, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
