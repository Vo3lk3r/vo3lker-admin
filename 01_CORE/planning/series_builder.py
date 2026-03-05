from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_FILE = ROOT / "01_CORE" / "planning" / "series_templates.json"
OUTPUT_ROOT = ROOT / "04_OUTPUT" / "series_plans"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "series_builder.log"


DEFAULT_TEMPLATES: dict[str, Any] = {
    "total_episodes": 30,
    "phases": [
        {"name": "Fundament", "from": 1, "to": 6, "pattern": "Grundlagen und Kontext"},
        {"name": "Setup", "from": 7, "to": 12, "pattern": "Tools und Struktur"},
        {"name": "Execution", "from": 13, "to": 20, "pattern": "Umsetzung Schritt fuer Schritt"},
        {"name": "Optimization", "from": 21, "to": 26, "pattern": "Metriken, Fehlerbehebung, Skalierung"},
        {"name": "Scale", "from": 27, "to": 30, "pattern": "Systematisierung und langfristige Routinen"},
    ],
    "curiosity_starters": ["Warum scheitern die meisten bei", "Was passiert, wenn du"],
    "explanation_starters": ["So baust du", "Schritt-fuer-Schritt zu"],
    "themes": ["Grundlagen", "Workflow", "Produktion", "Optimierung"],
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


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


def _phase_for_episode(episode: int, phases: list[dict[str, Any]]) -> dict[str, Any]:
    for phase in phases:
        start = int(phase.get("from", 1))
        end = int(phase.get("to", 1))
        if start <= episode <= end:
            return phase
    return {"name": "General", "pattern": "Kontinuierliche Verbesserung"}


def _build_episode(topic: str, episode: int, templates: dict[str, Any]) -> dict[str, Any]:
    curiosity = [str(x) for x in templates.get("curiosity_starters", []) if str(x).strip()]
    explanation = [str(x) for x in templates.get("explanation_starters", []) if str(x).strip()]
    themes = [str(x) for x in templates.get("themes", []) if str(x).strip()]
    phases = templates.get("phases", []) if isinstance(templates.get("phases", []), list) else []

    phase = _phase_for_episode(episode, [p for p in phases if isinstance(p, dict)])
    theme = themes[(episode - 1) % len(themes)] if themes else "Workflow"

    if episode % 2 == 1:
        start = curiosity[(episode - 1) % len(curiosity)] if curiosity else "Warum"
        title = f"{start} {topic}? Episode {episode}"
        hook = f"In Episode {episode} zeige ich den kritischen Hebel fuer {topic}, den fast alle uebersehen."
    else:
        start = explanation[(episode - 1) % len(explanation)] if explanation else "So baust du"
        title = f"{start} {topic}: Episode {episode}"
        hook = f"Episode {episode} liefert den konkreten Umsetzungsschritt fuer {topic} mit klarem Ergebnis."

    title = re.sub(r"\s+", " ", title).strip()
    hook = re.sub(r"\s+", " ", hook).strip()
    phase_name = str(phase.get("name", "General")).strip()
    phase_pattern = str(phase.get("pattern", "")).strip()
    final_theme = f"{phase_name} - {theme} ({phase_pattern})".strip()

    return {
        "episode": episode,
        "title": title,
        "hook": hook,
        "theme": final_theme,
    }


def _quality_check(episodes: list[dict[str, Any]]) -> None:
    if len(episodes) != 30:
        raise ValueError("Series must contain exactly 30 episodes")
    for row in episodes:
        title = str(row.get("title", "")).strip()
        hook = str(row.get("hook", "")).strip()
        if not title:
            raise ValueError(f"Empty title at episode {row.get('episode')}")
        if not hook:
            raise ValueError(f"Empty hook at episode {row.get('episode')}")


def build_series(topic: str) -> dict[str, Any]:
    clean_topic = str(topic or "").strip()
    if not clean_topic:
        raise ValueError("topic is required")

    templates = _read_json(TEMPLATES_FILE, DEFAULT_TEMPLATES)
    if not isinstance(templates, dict):
        templates = DEFAULT_TEMPLATES

    total = int(templates.get("total_episodes", 30))
    if total != 30:
        total = 30

    slug = _slugify(clean_topic)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    series_id = f"SERIES-{stamp}_{slug}"
    out_dir = (OUTPUT_ROOT / series_id).resolve(strict=False)

    if not _within(out_dir, OUTPUT_ROOT):
        raise PermissionError("output path outside 04_OUTPUT\\series_plans")
    if out_dir.exists():
        raise FileExistsError(f"series output already exists: {out_dir}")

    episodes = [_build_episode(clean_topic, ep, templates) for ep in range(1, total + 1)]
    _quality_check(episodes)

    titles_only = [{"episode": row["episode"], "title": row["title"]} for row in episodes]
    hooks_txt = "\n".join(f"E{row['episode']:02d}: {row['hook']}" for row in episodes) + "\n"

    manifest = {
        "series_id": series_id,
        "topic": clean_topic,
        "episodes": 30,
        "created_at": _now_iso(),
    }

    _write_json(out_dir / "series_manifest.json", manifest)
    _write_json(out_dir / "episodes.json", episodes)
    _write_json(out_dir / "episode_titles.json", titles_only)
    _write_text(out_dir / "hooks.txt", hooks_txt)

    result = {
        "ok": True,
        "series_id": series_id,
        "output_dir": str(out_dir),
        "episodes": 30,
    }
    _append_log("series_plan_created", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 30-episode series plan")
    parser.add_argument("--topic", required=True, help="Topic or niche for the series")
    args = parser.parse_args()

    try:
        result = build_series(args.topic)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("series_plan_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
