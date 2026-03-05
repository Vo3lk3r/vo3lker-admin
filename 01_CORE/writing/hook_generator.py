from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PATTERNS_FILE = ROOT / "01_CORE" / "writing" / "hook_patterns.json"
OUTPUT_ROOT = ROOT / "04_OUTPUT" / "hooks"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "hook_generator.log"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _slugify(text: str) -> str:
    value = str(text or "topic").strip().lower()
    value = value.replace("ae", "ae").replace("oe", "oe").replace("ue", "ue")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value[:48] if value else "topic"


def _sanitize_line(text: str) -> str:
    value = re.sub(r"\s+", " ", text.replace("\r", " ").replace("\n", " ")).strip()
    value = re.sub(r"[^A-Za-z0-9 .,!?\-:()]+", "", value)
    return value[:180].strip()


def _is_spam(line: str, banned: list[str]) -> bool:
    low = line.lower()
    for term in banned:
        t = str(term).strip().lower()
        if t and t in low:
            return True
    return False


def _load_patterns() -> tuple[dict[str, list[str]], list[str]]:
    data = _read_json(PATTERNS_FILE, {})
    if not isinstance(data, dict):
        data = {}
    patterns = data.get("patterns", {}) if isinstance(data.get("patterns", {}), dict) else {}
    cleaned: dict[str, list[str]] = {}
    for key, rows in patterns.items():
        if not isinstance(rows, list):
            continue
        cleaned[str(key)] = [str(r).strip() for r in rows if str(r).strip()]
    banned = data.get("banned_terms", []) if isinstance(data.get("banned_terms", []), list) else []
    return cleaned, [str(x).strip() for x in banned if str(x).strip()]


def generate_hooks(topic: str) -> dict[str, Any]:
    clean_topic = str(topic or "").strip()
    if not clean_topic:
        raise ValueError("topic or title is required")

    patterns, banned = _load_patterns()
    required_order = ["curiosity", "myth_vs_truth", "problem_reveal", "surprising_fact", "fast_tutorial"]

    raw_hooks: list[str] = []
    for key in required_order:
        rows = patterns.get(key, [])
        for row in rows:
            raw_hooks.append(row.format(topic=clean_topic))

    # deterministic fallback if fewer than 10 templates exist
    fallback = [
        f"Warum {clean_topic} oft stockt und wie du es sofort korrigierst.",
        f"Der einfache Startplan fuer {clean_topic} ohne unnoetige Schritte.",
        f"Was bei {clean_topic} zuerst sitzen muss, bevor du skalierst.",
        f"Kurz erklaert: {clean_topic} klar strukturieren und sauber umsetzen.",
        f"3 schnelle Pruefpunkte, damit {clean_topic} stabil laeuft.",
    ]

    all_hooks = raw_hooks + fallback
    unique: list[str] = []
    seen: set[str] = set()
    for hook in all_hooks:
        line = _sanitize_line(hook)
        if not line:
            continue
        if _is_spam(line, banned):
            continue
        if line.lower() in seen:
            continue
        seen.add(line.lower())
        unique.append(line)
        if len(unique) >= 10:
            break

    if len(unique) < 10:
        raise ValueError("unable to generate 10 safe hooks")

    # Build numbered output format 1..10
    lines = [f"{idx}. {text}" for idx, text in enumerate(unique[:10], start=1)]
    output_text = "\n".join(lines) + "\n"

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    out_dir = (OUTPUT_ROOT / f"HOOKS-{stamp}_{_slugify(clean_topic)}").resolve(strict=False)
    if not _within(out_dir, OUTPUT_ROOT):
        raise PermissionError("output path outside 04_OUTPUT\\hooks")
    if out_dir.exists():
        raise FileExistsError(f"output already exists: {out_dir}")

    out_file = out_dir / "hooks.txt"
    _write_text(out_file, output_text)

    result = {
        "ok": True,
        "topic": clean_topic,
        "output_dir": str(out_dir),
        "output_file": str(out_file),
        "count": 10,
    }
    _append_log("hooks_generated", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 10 strong hook lines in German")
    parser.add_argument("--topic", required=True, help="Topic or title")
    args = parser.parse_args()

    try:
        result = generate_hooks(args.topic)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("hooks_generation_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
