from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
TOPIC_RUNS_ROOT = ROOT / "04_OUTPUT" / "topic_runs"
CF_RUNS_ROOT = ROOT / "04_OUTPUT" / "content_factory_runs"
PIPELINE_RUNS_ROOT = ROOT / "04_OUTPUT" / "pipeline_runs"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "topic_orchestrator.log"
GUARDIAN_POLICY = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"

REQUIRED_SCRIPTS = [
    ROOT / "05_SCRIPTS" / "vo3lkr.ps1",
    ROOT / "05_SCRIPTS" / "vo3lkr_content_factory.ps1",
    ROOT / "05_SCRIPTS" / "vo3lkr_publish_pack.ps1",
    ROOT / "05_SCRIPTS" / "vo3lkr_shorts_pack.ps1",
    ROOT / "05_SCRIPTS" / "vo3lkr_ab_pack.ps1",
    ROOT / "05_SCRIPTS" / "vo3lkr_score_titles.ps1",
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _now().isoformat()


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _iso_now(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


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


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _slugify(text: str) -> str:
    val = str(text or "topic").strip().lower()
    val = val.replace("ae", "ae").replace("oe", "oe").replace("ue", "ue")
    val = re.sub(r"[^a-z0-9]+", "-", val)
    val = re.sub(r"-+", "-", val).strip("-")
    return val[:48] if val else "topic"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _preflight() -> dict[str, Any]:
    cwd = Path.cwd().resolve(strict=False)
    if str(cwd).lower() != str(ROOT).lower():
        raise PermissionError(f"Current directory must be {ROOT}")

    missing = [str(p) for p in REQUIRED_SCRIPTS if not p.exists()]
    scripts_ok = len(missing) == 0

    policy = _read_json(GUARDIAN_POLICY, {})
    quarantine_on = bool(policy.get("quarantine_enabled", False)) if isinstance(policy, dict) else False
    quarantine_reason = str(policy.get("quarantine_reason", "")) if isinstance(policy, dict) else ""

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as _:
        pass

    result = {
        "cwd": str(cwd),
        "scripts_ok": scripts_ok,
        "missing_scripts": missing,
        "quarantine_enabled": quarantine_on,
        "quarantine_reason": quarantine_reason,
    }
    _append_log("preflight", result)
    return result


def _run_factory(topic: str) -> dict[str, Any]:
    cmd = [
        "pwsh",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(ROOT / "05_SCRIPTS" / "vo3lkr.ps1"),
        "factory",
        "run",
        topic,
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "command": " ".join(cmd),
        "stdout": (proc.stdout or "")[-5000:],
        "stderr": (proc.stderr or "")[-2000:],
    }


def _latest_since(root: Path, prefix: str, since: float) -> Path | None:
    if not root.exists() or not root.is_dir():
        return None
    rows = [p for p in root.iterdir() if p.is_dir() and p.name.startswith(prefix)]
    if not rows:
        return None
    rows.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for row in rows:
        if row.stat().st_mtime >= since - 2:
            return row
    return rows[0]


def _discover_outputs(topic: str, run_started_ts: float) -> dict[str, Any]:
    latest_cf = _latest_since(CF_RUNS_ROOT, "CF-", run_started_ts)
    latest_pipe = _latest_since(PIPELINE_RUNS_ROOT, "RUN-", run_started_ts)

    data = {
        "topic": topic,
        "discovered_at": _iso_now(),
        "content_factory_run": str(latest_cf) if latest_cf else "",
        "pipeline_run": str(latest_pipe) if latest_pipe else "",
    }

    warnings: list[str] = []
    if latest_cf is None:
        warnings.append("Kein neuer Content-Factory-Run gefunden")
    if latest_pipe is None:
        warnings.append("Kein Pipeline-Run gefunden")

    artifacts: list[str] = []
    if latest_cf and (latest_cf / "manifest.json").exists():
        manifest = _read_json(latest_cf / "manifest.json", {})
        mods = manifest.get("modules", {}) if isinstance(manifest, dict) else {}
        if isinstance(mods, dict):
            for key, row in mods.items():
                if isinstance(row, dict) and bool(row.get("ok", False)):
                    artifacts.append(str(key))
                elif isinstance(row, dict):
                    warnings.append(f"Modul {key} fehlgeschlagen oder blockiert")
        data["factory_manifest"] = str(latest_cf / "manifest.json")

    data["artifacts_modules_ok"] = sorted(set(artifacts))
    data["warnings"] = warnings
    return data


def _topic_dir(topic: str) -> Path:
    now_dt = _now()
    stamp = f"{now_dt.strftime('%Y%m%d-%H%M%S')}-{int(now_dt.microsecond / 1000):03d}"
    return (TOPIC_RUNS_ROOT / f"TOPIC-{stamp}_{_slugify(topic)}").resolve(strict=False)


def _summary_de(topic: str, paths_data: dict[str, Any]) -> str:
    modules = paths_data.get("artifacts_modules_ok", []) if isinstance(paths_data.get("artifacts_modules_ok"), list) else []
    warnings = paths_data.get("warnings", []) if isinstance(paths_data.get("warnings"), list) else []
    lines = [
        f"# Topic Summary: {topic}",
        "",
        "## Thema",
        f"- {topic}",
        "",
        "## Was wurde generiert",
        f"- Module erfolgreich: {', '.join(modules) if modules else 'Keine bestaetigten Module'}",
        "- Erwartete Artefakte: Packs, Skripte, Titel, Hooks, Captions (sofern Module verfuegbar)",
        "",
        "## Wo sind die Dateien",
        f"- Content Factory Run: {paths_data.get('content_factory_run', '')}",
        f"- Pipeline Run: {paths_data.get('pipeline_run', '')}",
        f"- Factory Manifest: {paths_data.get('factory_manifest', '')}",
        "",
        "## Warnungen",
    ]
    if warnings:
        for w in warnings:
            lines.append(f"- {w}")
    else:
        lines.append("- Keine Warnungen")

    # Failsafe TODO if required module missing
    required = ["series_builder", "publish_pack", "shorts_pack", "ab_pack", "title_scorer", "hook_generator", "caption_styler"]
    missing = [m for m in required if m not in modules]
    if missing:
        lines.extend(["", "## TODO", f"- Fehlende/gebockte Module pruefen: {', '.join(missing)}"])

    return "\n".join(lines) + "\n"


def _build_topic_manifest(topic_dir: Path, topic: str, paths_data: dict[str, Any]) -> dict[str, Any]:
    file_rows = []
    for file in sorted(topic_dir.rglob("*")):
        if not file.is_file():
            continue
        if file.name.lower() == "topic_pack.zip":
            continue
        rel = file.relative_to(topic_dir).as_posix()
        file_rows.append({"path": rel, "size": file.stat().st_size, "sha256": _sha256_file(file)})
    return {
        "topic": topic,
        "created_at": _iso_now(),
        "paths": paths_data,
        "files": file_rows,
    }


def _zip_topic_folder(topic_dir: Path) -> Path:
    zip_path = topic_dir / "topic_pack.zip"
    with ZipFile(zip_path, mode="w", compression=ZIP_DEFLATED) as zf:
        for file in sorted(topic_dir.rglob("*")):
            if not file.is_file():
                continue
            if file.resolve(strict=False) == zip_path.resolve(strict=False):
                continue
            arc = file.relative_to(topic_dir).as_posix()
            zf.write(file, arcname=arc)
    return zip_path


def _write_index() -> Path:
    TOPIC_RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    rows = [p for p in TOPIC_RUNS_ROOT.iterdir() if p.is_dir() and p.name.startswith("TOPIC-")]
    rows.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    lines = ["# Topic Runs Index", ""]
    for row in rows:
        paths_json = _read_json(row / "paths.json", {})
        summary = row / "summary_de.md"
        pack = row / "topic_pack.zip"
        lines.append(f"## {row.name}")
        lines.append(f"- Ordner: {row}")
        lines.append(f"- Summary: {summary if summary.exists() else 'missing'}")
        lines.append(f"- Pack: {pack if pack.exists() else 'missing'}")
        if isinstance(paths_json, dict):
            lines.append(f"- CF Run: {paths_json.get('content_factory_run', '')}")
            lines.append(f"- Pipeline Run: {paths_json.get('pipeline_run', '')}")
        lines.append("")
    idx = TOPIC_RUNS_ROOT / "INDEX.md"
    _write_text(idx, "\n".join(lines))
    return idx


def orchestrate(topics: list[str]) -> dict[str, Any]:
    preflight = _preflight()
    if not preflight.get("scripts_ok", False):
        raise RuntimeError(f"Missing required scripts: {preflight.get('missing_scripts', [])}")

    TOPIC_RUNS_ROOT.mkdir(parents=True, exist_ok=True)

    per_topic: list[dict[str, Any]] = []
    for raw in topics:
        topic = str(raw).strip()
        if not topic:
            continue
        start_ts = _now().timestamp()
        cmd_result = _run_factory(topic)
        paths_data = _discover_outputs(topic, start_ts)

        topic_dir = _topic_dir(topic)
        if not _within(topic_dir, TOPIC_RUNS_ROOT):
            raise PermissionError("topic_dir outside 04_OUTPUT\\topic_runs")
        topic_dir.mkdir(parents=True, exist_ok=False)

        _write_json(topic_dir / "paths.json", paths_data)
        summary = _summary_de(topic, paths_data)
        _write_text(topic_dir / "summary_de.md", summary)

        manifest = _build_topic_manifest(topic_dir, topic, paths_data)
        _write_json(topic_dir / "manifest.json", manifest)
        zip_path = _zip_topic_folder(topic_dir)

        result = {
            "topic": topic,
            "command": cmd_result,
            "topic_dir": str(topic_dir),
            "zip": str(zip_path),
            "paths_json": str(topic_dir / "paths.json"),
            "summary": str(topic_dir / "summary_de.md"),
            "ok": bool(cmd_result.get("ok", False)),
        }
        per_topic.append(result)
        _append_log("topic_run", result)

    index = _write_index()
    final = {
        "ok": True,
        "topics_total": len(per_topic),
        "topic_runs": per_topic,
        "index": str(index),
    }
    _append_log("topic_orchestrator_done", {"topics_total": len(per_topic), "index": str(index)})
    return final


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Topic Orchestrator")
    parser.add_argument("--topic", action="append", dest="topics", default=[])
    args = parser.parse_args()

    if not args.topics:
        print(json.dumps({"ok": False, "error": "no_topics_provided"}, ensure_ascii=True, indent=2))
        return 1

    try:
        result = orchestrate(args.topics)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("topic_orchestrator_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
