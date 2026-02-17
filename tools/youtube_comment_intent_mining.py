from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

INTENT_KEYWORDS = {
    "kaufen": ["kaufen", "preis", "angebot", "kurs", "link", "kosten"],
    "umsetzen": ["wie", "schritt", "anleitung", "plan", "checkliste"],
    "zweifel": ["zweifel", "fake", "stimmt", "beweis", "quelle"],
}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_events(path: Path, window: int) -> list[dict]:
    if not path.exists():
        return []
    out: list[dict] = []
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for line in lines[-max(1, window * 30) :]:
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def _score_intent(text: str) -> str:
    t = text.lower()
    best = "umsetzen"
    best_score = -1
    for intent, words in INTENT_KEYWORDS.items():
        score = sum(1 for w in words if w in t)
        if score > best_score:
            best = intent
            best_score = score
    return best


def _build(events: list[dict]) -> dict:
    counts = Counter()
    rows = []
    for e in events:
        note = str(e.get("note", ""))
        source = str(e.get("source", ""))
        event = str(e.get("event", ""))
        probe = f"{note} {source} {event}".strip()
        intent = _score_intent(probe)
        counts[intent] += 1
        rows.append({"run_id": str(e.get("run_id", "")), "source": source, "event": event, "intent": intent})
    dominant = counts.most_common(1)[0][0] if counts else "umsetzen"
    actions = [
        f"produce_3_scripts_targeting_intent:{dominant}",
        "pin_comment_with_offer_plus_next_step",
        "inject_faq_block_into_description_for_top_intent",
    ]
    return {
        "events_analyzed": len(events),
        "intent_counts": dict(counts),
        "dominant_intent": dominant,
        "actions": actions,
        "rows": rows[:30],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Comment Intent Mining",
        "",
        f"- events_analyzed: {payload.get('events_analyzed', 0)}",
        f"- dominant_intent: {payload.get('dominant_intent', 'unknown')}",
        "",
        "## Intent Counts",
    ]
    for k, v in payload.get("intent_counts", {}).items():
        lines.append(f"- {k}: {v}")
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Infer audience intent from conversion/event text proxies.")
    parser.add_argument("--events", default="output/autopilot/conversion_events.jsonl")
    parser.add_argument("--window", type=int, default=30)
    parser.add_argument("--json-out", default="output/autopilot/comment_intent_mining.json")
    parser.add_argument("--md-out", default="output/autopilot/comment_intent_mining.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_collect_events(root / args.events, args.window))
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
