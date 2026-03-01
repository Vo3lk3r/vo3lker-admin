#!/usr/bin/env python3
"""Generate phase workflows from a compact JSON definition."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

TEMPLATE = """name: {name}

on:
  schedule:
    - cron: "{cron}"
  workflow_dispatch:

jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python {script}
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/phase_workflows.json")
    parser.add_argument("--out-dir", default=".github/workflows/generated")
    args = parser.parse_args()

    cfg_path = Path(args.config)
    if not cfg_path.exists():
        print(f"[WARN] no config file at {cfg_path}; nothing generated")
        return 0

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    items = cfg.get("workflows", [])
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for item in items:
        name = item["name"]
        cron = item["cron"]
        script = item["script"]
        body = TEMPLATE.format(name=name, cron=cron, script=script)
        target = out_dir / f"{name.lower().replace(' ', '-')}.yml"
        target.write_text(body, encoding="utf-8")
        print(f"generated {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
