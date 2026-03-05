from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SCHEMA_FILE = ROOT / "01_CORE" / "assets" / "hooks" / "hooks_schema.json"
REGISTRY_FILE = ROOT / "01_CORE" / "assets" / "hooks" / "hooks_registry.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "asset_hooks.log"
OUTPUT_ROOT = ROOT / "04_OUTPUT" / "assets_plans"
PIPELINE_ROOT = ROOT / "04_OUTPUT" / "pipeline_runs"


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


def _validate_output_path(path: Path) -> dict[str, Any]:
    if not _within(path, OUTPUT_ROOT):
        return {"ok": False, "reason": "outside_assets_plan_root"}
    try:
        from guardian.guardian_engine import validate_path

        result = validate_path(str(path))
        if not bool(result.get("allowed", False)):
            return {"ok": False, "reason": str(result.get("reason", "guardian_blocked"))}
    except Exception:
        pass
    return {"ok": True}


def _safe_run_dir(input_run: str | None) -> Path:
    if not input_run:
        raise ValueError("input_run is required")
    p = Path(input_run)
    if not p.is_absolute():
        p = (ROOT / p).resolve(strict=False)
    else:
        p = p.resolve(strict=False)
    if not _within(p, PIPELINE_ROOT):
        raise PermissionError("input_run must be inside 04_OUTPUT\\pipeline_runs")
    if not p.exists() or not p.is_dir():
        raise FileNotFoundError(f"input_run not found: {p}")
    return p


def _derive_run_id(run_dir: Path | None, explicit_run_id: str | None) -> str:
    if explicit_run_id and explicit_run_id.strip():
        rid = explicit_run_id.strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{4,64}", rid):
            raise ValueError("Invalid run_id format")
        return rid
    if run_dir is not None:
        return run_dir.name
    return datetime.now(timezone.utc).strftime("RUN-%Y%m%d-%H%M")


def _extract_source(run_dir: Path | None, script_text: str | None) -> dict[str, Any]:
    niche = "general"
    script = ""
    titles: list[str] = []

    if run_dir is not None:
        research = _read_json(run_dir / "research.json", {})
        if isinstance(research, dict):
            niche = str(research.get("niche", niche)).strip() or niche
        script_file = run_dir / "script_de.md"
        if script_file.exists():
            script = script_file.read_text(encoding="utf-8", errors="replace")
        titles_obj = _read_json(run_dir / "titles.json", {})
        if isinstance(titles_obj, dict) and isinstance(titles_obj.get("titles"), list):
            titles = [str(x).strip() for x in titles_obj.get("titles", []) if str(x).strip()]

    if script_text and script_text.strip():
        script = script_text.strip()

    if not script:
        script = "Sicherer Content-Run mit klarer Struktur und messbaren Outputs."

    lines = [ln.strip("- ").strip() for ln in script.splitlines() if ln.strip()]
    if not lines:
        lines = [script.strip()]

    return {"niche": niche, "script": script, "lines": lines, "titles": titles}


def _active_hooks() -> set[str]:
    data = _read_json(REGISTRY_FILE, {"hooks": []})
    rows = data.get("hooks", []) if isinstance(data, dict) else []
    result: set[str] = set()
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict):
                continue
            if bool(row.get("enabled", False)):
                result.add(str(row.get("id", "")).strip())
    return result


def generate_asset_plans(run_id: str | None = None, input_run: str | None = None, script_text: str | None = None) -> dict[str, Any]:
    run_dir = _safe_run_dir(input_run) if input_run else None
    resolved_run_id = _derive_run_id(run_dir, run_id)

    out_dir = (OUTPUT_ROOT / resolved_run_id).resolve(strict=False)
    check = _validate_output_path(out_dir)
    if not check.get("ok", False):
        raise PermissionError(f"output blocked: {check.get('reason', 'invalid_path')}")

    source = _extract_source(run_dir, script_text)
    active = _active_hooks()
    out_dir.mkdir(parents=True, exist_ok=True)

    words = [w for w in source["script"].replace("\n", " ").split(" ") if w.strip()]
    pace = 145 if len(words) <= 120 else 155

    plans: dict[str, Path] = {}

    if "thumbnail_plan" in active:
        title_candidates = source["titles"][:3] if source["titles"] else [f"{source['niche']}: Schnellstart"]
        payload = {
            "run_id": resolved_run_id,
            "niche": source["niche"],
            "title_candidates": title_candidates,
            "text_overlay": ["Problem in 3 Wörtern", "Klare Lösung", "Call-to-Action"],
            "composition_notes": "High contrast foreground, 1 focal point, readable text under 6 words.",
        }
        p = out_dir / "thumbnail_plan.json"
        _write_json(p, payload)
        plans["thumbnail_plan"] = p

    if "tts_plan" in active:
        payload = {
            "run_id": resolved_run_id,
            "language": "de-DE",
            "voice": "neutral_friendly",
            "pace_wpm": pace,
            "tone": "klar, direkt, professionell",
            "notes": "Kurze Pausen nach Hooks und CTA.",
        }
        p = out_dir / "tts_plan.json"
        _write_json(p, payload)
        plans["tts_plan"] = p

    if "broll_plan" in active:
        shot_list = []
        for idx, line in enumerate(source["lines"][:8], start=1):
            shot_list.append({"idx": idx, "shot": "medium", "duration_sec": 3 + (idx % 2), "note": line[:120]})
        payload = {
            "run_id": resolved_run_id,
            "niche": source["niche"],
            "shot_list": shot_list,
            "transition_notes": "Schnelle Schnitte, harte Cuts zwischen Problem und Loesung.",
        }
        p = out_dir / "broll_plan.json"
        _write_json(p, payload)
        plans["broll_plan"] = p

    if "captions_plan" in active:
        payload = {
            "run_id": resolved_run_id,
            "style": "center_bottom, high_contrast, 2_lines_max",
            "line_rules": "Max 42 chars per line, wichtige Begriffe gross schreiben.",
            "highlight_words": ["JETZT", "SCHRITT", "SYSTEM", "ERGEBNIS"],
        }
        p = out_dir / "captions_plan.json"
        _write_json(p, payload)
        plans["captions_plan"] = p

    result = {
        "ok": True,
        "run_id": resolved_run_id,
        "output_dir": str(out_dir),
        "plans": {k: str(v) for k, v in plans.items()},
    }
    _append_log("asset_plans_generated", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate safe asset plans (no external execution)")
    parser.add_argument("--run-id", default="")
    parser.add_argument("--input-run", default="")
    parser.add_argument("--script-text", default="")
    args = parser.parse_args()

    try:
        result = generate_asset_plans(
            run_id=args.run_id.strip() or None,
            input_run=args.input_run.strip() or None,
            script_text=args.script_text.strip() or None,
        )
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("asset_plans_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
