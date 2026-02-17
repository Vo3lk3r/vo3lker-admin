from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _offer_for_style(style: str) -> str:
    mapping = {
        "tech_authority": "ai_skill_blueprint",
        "mystery_shock": "attention_reset_bootcamp",
        "spiritual_deep": "focus_clarity_protocol",
        "urban_impact": "execution_sprint_system",
    }
    return mapping.get(style, "core_starter_offer")


def _build(conversion: dict, limit: int) -> dict:
    winners = conversion.get("top_winners", []) or []
    rows = []
    for row in winners[: max(1, limit)]:
        style = str(row.get("style", "unknown"))
        topic = str(row.get("topic", ""))
        sales = int(row.get("sales", 0))
        offer = _offer_for_style(style)
        confidence = min(0.95, 0.5 + sales * 0.1)
        rows.append(
            {
                "run_id": row.get("run_id"),
                "style": style,
                "topic": topic,
                "offer": offer,
                "confidence": round(confidence, 2),
            }
        )
    return {
        "matches": rows,
        "actions": ["pin_offer_specific_link_per_winner", "align_description_opening_with_offer_outcome"],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = ["# Offer Topic Match", "", "## Matches"]
    for row in payload.get("matches", []):
        lines.append(
            f"- {row.get('run_id')}: {row.get('style')} -> {row.get('offer')} (confidence={row.get('confidence')})"
        )
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Map best-performing topics/styles to monetization offers.")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--json-out", default="output/autopilot/offer_topic_match.json")
    parser.add_argument("--md-out", default="output/autopilot/offer_topic_match.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_load(root / args.conversion), args.limit)
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
