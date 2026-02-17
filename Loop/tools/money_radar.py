from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PACK_ROOT / "data"
CANDIDATES = DATA_DIR / "candidates.json"
OUT_DIR = PACK_ROOT / "reports" / "daily"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def opportunity_score(c: dict) -> int:
    return max(
        0,
        min(
            100,
            int(c.get("demand", 0))
            + int(c.get("competition", 0))
            + int(c.get("margin", 0))
            + int(c.get("effort", 0))
            + int(c.get("risk", 0)),
        ),
    )


def ensure_template():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if CANDIDATES.exists():
        return
    template = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "items": [
            {
                "title": "Beispiel: PDF-Produkt (Nische X) + Digistore",
                "one_liner": "Nutzen in 1 Satz.",
                "next_action": "Landing Draft + 1 Offer + 1 CTA Link erstellen.",
                "demand": 18,
                "competition": 12,
                "margin": 15,
                "effort": 10,
                "risk": 16,
            }
        ],
    }
    CANDIDATES.write_text(json.dumps(template, ensure_ascii=False, indent=2), encoding="utf-8")


def scan():
    ensure_template()
    print("OK. Edit:", CANDIDATES)


def daily_top1():
    ensure_template()
    data = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    items = data.get("items", [])
    if not items:
        print("No items.")
        return 2
    scored = [(opportunity_score(i), i) for i in items]
    scored.sort(key=lambda x: x[0], reverse=True)
    top_score, top = scored[0]
    report = {
        "date": time.strftime("%Y-%m-%d"),
        "top1_score": top_score,
        "top1": top,
        "all_scores": [{"score": s, "title": i.get("title", "")} for s, i in scored[:10]],
    }
    out = OUT_DIR / f"DAILY_TOP1_{time.strftime('%Y-%m-%d')}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote:", out)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["scan", "daily_top1"], required=True)
    args = ap.parse_args()
    if args.mode == "scan":
        scan()
        return 0
    return daily_top1()


if __name__ == "__main__":
    raise SystemExit(main())
