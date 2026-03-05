from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RULES_FILE = ROOT / "01_CORE" / "scoring" / "title_rules.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "title_scorer.log"


DEFAULT_RULES: dict[str, Any] = {
    "weights": {
        "clarity": 25,
        "curiosity_gap": 20,
        "specificity": 20,
        "length_sweet_spot": 20,
        "language_german": 15,
    },
    "length": {"ideal_min": 30, "ideal_max": 70, "hard_min": 18, "hard_max": 100},
    "banned_patterns": ["1000%", "garantiert reich", "schock", "klick jetzt sofort"],
    "curiosity_markers": ["?", "vs", "aber", "statt", "warum", "wie"],
    "specificity_patterns": [r"\b\d+\b", "schritte", "minuten", "tage", "checkliste", "plan"],
    "keyword_candidates": ["workflow", "automatisierung", "revenue", "content", "system", "lokal", "pipeline"],
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _load_titles(path: Path) -> list[str]:
    data = _read_json(path, None)
    if isinstance(data, dict) and isinstance(data.get("titles"), list):
        return [str(t).strip() for t in data["titles"] if str(t).strip()]
    if isinstance(data, list):
        return [str(t).strip() for t in data if str(t).strip()]
    raise ValueError("Input file must be JSON with {'titles':[...]} or a string array")


def _german_heuristic(title: str) -> bool:
    low = title.lower()
    markers = [" der ", " die ", " das ", " und ", " fuer ", "mit ", "ohne ", "wie "]
    if any(m in f" {low} " for m in markers):
        return True
    umlauts = any(ch in low for ch in ["ae", "oe", "ue", "ss", "ä", "ö", "ü"])
    return umlauts


def _first_keyword_pos(title: str, keywords: list[str]) -> int | None:
    low = title.lower()
    positions = [low.find(k.lower()) for k in keywords if low.find(k.lower()) >= 0]
    if not positions:
        return None
    return min(positions)


def _score_title(title: str, rules: dict[str, Any]) -> dict[str, Any]:
    weights = rules.get("weights", DEFAULT_RULES["weights"])
    length_rules = rules.get("length", DEFAULT_RULES["length"])
    banned_patterns = [str(x).lower() for x in rules.get("banned_patterns", [])]
    curiosity = [str(x).lower() for x in rules.get("curiosity_markers", [])]
    specificity = [str(x) for x in rules.get("specificity_patterns", [])]
    keywords = [str(x).lower() for x in rules.get("keyword_candidates", [])]

    reasons: list[str] = []
    improvements: list[str] = []
    score = 0.0
    low = title.lower()

    # clarity
    pos = _first_keyword_pos(title, keywords)
    clarity_weight = float(weights.get("clarity", 25))
    if pos is None:
        reasons.append("kein klares keyword")
        improvements.append("Relevantes Keyword frueh im Titel platzieren")
    elif pos <= 18:
        score += clarity_weight
        reasons.append("keyword frueh im titel")
    elif pos <= 35:
        score += clarity_weight * 0.6
        reasons.append("keyword vorhanden")
        improvements.append("Keyword weiter nach vorne ziehen")
    else:
        score += clarity_weight * 0.2
        reasons.append("keyword zu spaet")
        improvements.append("Keyword im ersten Titelteil nennen")

    # curiosity gap
    curiosity_weight = float(weights.get("curiosity_gap", 20))
    if any(marker in low for marker in curiosity):
        score += curiosity_weight
        reasons.append("curiosity gap vorhanden")
    else:
        score += curiosity_weight * 0.25
        reasons.append("wenig kontrast/frage")
        improvements.append("Frage oder Kontrast (z. B. 'statt') hinzufuegen")

    # specificity
    specificity_weight = float(weights.get("specificity", 20))
    spec_hits = 0
    for pattern in specificity:
        if pattern.startswith("\\") or "\\b" in pattern or pattern.startswith("^"):
            if re.search(pattern, low):
                spec_hits += 1
        elif pattern.lower() in low:
            spec_hits += 1
    if spec_hits >= 2:
        score += specificity_weight
        reasons.append("konkreter nutzen")
    elif spec_hits == 1:
        score += specificity_weight * 0.6
        reasons.append("teilweise konkret")
        improvements.append("Mehr konkrete Zahl/Versprechen ergaenzen")
    else:
        score += specificity_weight * 0.2
        reasons.append("zu allgemein")
        improvements.append("Konkrete Zahl oder Zeitrahmen ergaenzen")

    # length sweet spot
    length_weight = float(weights.get("length_sweet_spot", 20))
    n = len(title)
    ideal_min = int(length_rules.get("ideal_min", 30))
    ideal_max = int(length_rules.get("ideal_max", 70))
    hard_min = int(length_rules.get("hard_min", 18))
    hard_max = int(length_rules.get("hard_max", 100))

    if ideal_min <= n <= ideal_max:
        score += length_weight
        reasons.append("laenge im sweet spot")
    elif hard_min <= n <= hard_max:
        score += length_weight * 0.5
        reasons.append("laenge akzeptabel")
        improvements.append("Titel auf 30-70 Zeichen optimieren")
    else:
        score += length_weight * 0.1
        reasons.append("laenge unguenstig")
        improvements.append("Titellaenge stark anpassen")

    # language
    lang_weight = float(weights.get("language_german", 15))
    if _german_heuristic(title):
        score += lang_weight
        reasons.append("deutschsprachiger stil")
    else:
        score += lang_weight * 0.2
        reasons.append("sprache unklar")
        improvements.append("Deutsche Formulierung klarer machen")

    # banned patterns penalty
    penalty = 0.0
    for banned in banned_patterns:
        if banned and banned in low:
            penalty += 25.0
            reasons.append(f"banned pattern: {banned}")
            improvements.append("Clickbait-Muster entfernen")
    score = max(0.0, min(100.0, score - penalty))

    improvement = improvements[0] if improvements else "Titel ist bereits gut ausbalanciert"
    return {
        "title": title,
        "score": round(score, 2),
        "reasons": reasons,
        "suggested_improvement": improvement,
    }


def score_titles(input_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    safe_input = input_path.resolve(strict=False)
    if not safe_input.exists() or not safe_input.is_file():
        raise FileNotFoundError(f"Input not found: {safe_input}")
    try:
        safe_input.relative_to(ROOT)
    except ValueError:
        raise PermissionError("Input must be inside sandbox root") from None

    rules = _read_json(RULES_FILE, DEFAULT_RULES)
    if not isinstance(rules, dict):
        rules = DEFAULT_RULES

    titles = _load_titles(safe_input)
    ranked = [_score_title(t, rules) for t in titles]
    ranked.sort(key=lambda x: float(x["score"]), reverse=True)

    target = output_path if output_path is not None else safe_input.parent / "ranked_titles.json"
    safe_target = target.resolve(strict=False)
    try:
        safe_target.relative_to(ROOT)
    except ValueError:
        raise PermissionError("Output must be inside sandbox root") from None

    payload = {
        "generated_at": _now_iso(),
        "input": str(safe_input),
        "count": len(ranked),
        "ranked_titles": ranked,
    }
    safe_target.parent.mkdir(parents=True, exist_ok=True)
    safe_target.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    result = {"ok": True, "input": str(safe_input), "output": str(safe_target), "count": len(ranked)}
    _append_log("title_scored", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Score and rank titles by deterministic CTR heuristics")
    parser.add_argument("--input", required=True, help="Path to titles.json")
    parser.add_argument("--output", default="", help="Optional output path for ranked_titles.json")
    args = parser.parse_args()

    try:
        out = Path(args.output) if args.output.strip() else None
        result = score_titles(Path(args.input), out)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("title_scored_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
