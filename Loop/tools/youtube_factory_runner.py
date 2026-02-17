from __future__ import annotations

import argparse
import time
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
OUT = PACK_ROOT / "reports" / "daily"
OUT.mkdir(parents=True, exist_ok=True)


def plan():
    date = time.strftime("%Y-%m-%d")
    p = OUT / f"YT_PLAN_{date}.md"
    if p.exists():
        print("Already exists:", p)
        return 0
    p.write_text(
        "# YT PLAN (Daily)\n\n"
        "## Topic/Angle\n- \n\n"
        "## Hook (0–7s)\n- \n\n"
        "## Outline (3–5 Punkte)\n1) \n2) \n3) \n\n"
        "## Voice\n- \n\n"
        "## Visual Plan\n- \n\n"
        "## Packaging\n- Title A/B:\n- Thumbnail A/B:\n- Chapters:\n\n"
        "## Release Gate\n- Gate 3 Freigabe: pending\n",
        encoding="utf-8",
    )
    print("Wrote:", p)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["plan"], required=True)
    ap.parse_args()
    return plan()


if __name__ == "__main__":
    raise SystemExit(main())
