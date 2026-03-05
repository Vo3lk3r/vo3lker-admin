from __future__ import annotations

import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kpi_engine import compute_topic_kpi
from topic_slugger import slugify_topic

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "orchestrator" / "orchestrator_config.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "topic_orchestrator.log"
GUARDIAN_POLICY = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"
RUN_STATE_FILE = ROOT / "01_CORE" / "orchestrator" / "run_state.json"
CANCEL_FLAG_FILE = ROOT / "01_CORE" / "orchestrator" / "cancel.flag"
RUN_ID = os.environ.get("VO3LKR_TOPIC_RUN_ID", "").strip()
CURRENT_RUN_ID = RUN_ID if RUN_ID else f"TRUN-LOCAL-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
PUBLISH_PACK_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_publish_pack.ps1"
SHORTS_PACK_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_shorts_pack.ps1"
AB_PACK_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_ab_pack.ps1"
TITLE_SCORE_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_score_titles.ps1"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _now().isoformat()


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
    row: dict[str, Any] = {"time": _iso_now(), "event": event, "payload": payload}
    if CURRENT_RUN_ID:
        row["run_id"] = CURRENT_RUN_ID
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _write_run_state(status: str, extras: dict[str, Any] | None = None) -> None:
    payload = {
        "run_id": CURRENT_RUN_ID,
        "pid": os.getpid(),
        "started_at": _iso_now(),
        "status": status,
        "updated_at": _iso_now(),
    }
    existing = _read_json(RUN_STATE_FILE, {})
    if isinstance(existing, dict):
        existing_started = str(existing.get("started_at", "")).strip()
        existing_run_id = str(existing.get("run_id", "")).strip()
        if existing_started and existing_run_id == CURRENT_RUN_ID:
            payload["started_at"] = existing_started
    if extras:
        payload.update(extras)
    _write_json(RUN_STATE_FILE, payload)


def _cancel_requested() -> tuple[bool, str]:
    data = _read_json(CANCEL_FLAG_FILE, {})
    if not isinstance(data, dict):
        return (False, "")
    run_id = str(data.get("run_id", "")).strip()
    if run_id != CURRENT_RUN_ID:
        return (False, "")
    requested_at = str(data.get("requested_at", "")).strip()
    return (True, requested_at)


def _write_abort_summary(topic_dir: Path, topic: str, stage: str) -> None:
    text = (
        f"# Zusammenfassung\n\n"
        f"- Topic: {topic}\n"
        f"- Status: abgebrochen\n"
        f"- Lauf-ID: {CURRENT_RUN_ID}\n"
        f"- Phase: {stage}\n"
        f"- Zeit: {_iso_now()}\n"
    )
    _write_text(topic_dir / "summary_de.md", text)


def _compute_topic_kpi_safe(topic_dir: Path, status: str) -> dict[str, Any]:
    try:
        kpi = compute_topic_kpi(topic_dir, run_id=CURRENT_RUN_ID)
    except Exception as exc:
        _append_log("topic_kpi_failed", {"topic_dir": str(topic_dir), "error": str(exc)})
        kpi = {
            "run_id": CURRENT_RUN_ID,
            "topic": topic_dir.name,
            "files_count": 0,
            "has_publish_pack": False,
            "has_shorts_pack": False,
            "has_ab_pack": False,
            "titles_count": 0,
            "hooks_count": 0,
            "captions_present": False,
            "checklists_present": False,
            "errors_in_logs": 1,
            "score_0_100": 0,
            "score_reasons": ["kpi_engine_error"],
        }
    kpi["status"] = status
    _write_json(topic_dir / "kpi_score.json", kpi)
    return kpi


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _guardian_state() -> dict[str, Any]:
    policy = _read_json(GUARDIAN_POLICY, {})
    if not isinstance(policy, dict):
        return {"quarantine_enabled": False, "quarantine_reason": ""}
    return {
        "quarantine_enabled": bool(policy.get("quarantine_enabled", False)),
        "quarantine_reason": str(policy.get("quarantine_reason", "")),
    }


def _preflight(config: dict[str, Any]) -> dict[str, Any]:
    cwd = Path.cwd().resolve(strict=False)
    if str(cwd).lower() != str(ROOT).lower():
        raise PermissionError(f"Current directory must be {ROOT}")

    required = config.get("required_scripts", []) if isinstance(config, dict) else []
    if not isinstance(required, list):
        required = []
    missing: list[str] = []
    for rel in required:
        p = (ROOT / str(rel)).resolve(strict=False)
        if not p.exists():
            missing.append(str(rel))

    output_root = (ROOT / str(config.get("output_root", "04_OUTPUT\\topic_runs"))).resolve(strict=False)
    allowed_output_root = (ROOT / "04_OUTPUT" / "topic_runs").resolve(strict=False)
    if output_root != allowed_output_root:
        raise ValueError("output_root must be exactly 04_OUTPUT\\topic_runs")
    output_root.mkdir(parents=True, exist_ok=True)

    guard = _guardian_state()
    result = {
        "cwd": str(cwd),
        "missing_scripts": missing,
        "scripts_ok": len(missing) == 0,
        **guard,
    }
    _append_log("preflight", result)
    if missing:
        raise FileNotFoundError(f"Missing required scripts: {missing}")
    return result


def _run_command(topic: str, config: dict[str, Any]) -> dict[str, Any]:
    use_ops = bool(config.get("prefer_one_command_ops", True))
    main_script = ROOT / "05_SCRIPTS" / "vo3lkr.ps1"
    fallback_script = ROOT / "05_SCRIPTS" / "vo3lkr_content_factory.ps1"

    if use_ops and main_script.exists():
        cmd = [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(main_script),
            "factory",
            "run",
            topic,
        ]
    else:
        fb = config.get("factory_fallback", {}) if isinstance(config, dict) else {}
        episodes = int(fb.get("episodes", 3)) if isinstance(fb, dict) else 3
        mode = str(fb.get("mode", "full")) if isinstance(fb, dict) else "full"
        cmd = [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(fallback_script),
            "-Topic",
            topic,
            "-Episodes",
            str(episodes),
            "-Mode",
            mode,
        ]

    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "command": " ".join(cmd),
        "stdout": (proc.stdout or "")[-4000:],
        "stderr": (proc.stderr or "")[-2000:],
    }


def _run_auto_step(label: str, script: Path, args: list[str]) -> dict[str, Any]:
    if not script.exists():
        warning = {"ok": False, "warning": "script_missing", "script": str(script), "label": label}
        _append_log("auto_step_warning", warning)
        return warning
    cmd = [
        "pwsh",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        *args,
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
    payload = {
        "ok": proc.returncode == 0,
        "label": label,
        "script": str(script),
        "exit_code": proc.returncode,
        "command": " ".join(cmd),
        "stdout": (proc.stdout or "")[-3000:],
        "stderr": (proc.stderr or "")[-2000:],
    }
    _append_log("auto_step_result", payload)
    return payload


def _run_auto_packs(config: dict[str, Any], latest_pipe: Path | None) -> dict[str, Any]:
    steps: dict[str, Any] = {}
    if latest_pipe is None:
        _append_log("auto_step_warning", {"warning": "pipeline_run_not_found"})
        return {"warning": "pipeline_run_not_found", "steps": steps}

    run_path = str(latest_pipe.resolve(strict=False))

    if bool(config.get("auto_publish_pack", False)):
        steps["publish_pack"] = _run_auto_step("publish_pack", PUBLISH_PACK_SCRIPT, [run_path])
    else:
        steps["publish_pack"] = {"ok": False, "warning": "disabled"}

    if bool(config.get("auto_shorts_pack", False)):
        steps["shorts_pack"] = _run_auto_step("shorts_pack", SHORTS_PACK_SCRIPT, ["-InputRun", run_path])
    else:
        steps["shorts_pack"] = {"ok": False, "warning": "disabled"}

    if bool(config.get("auto_ab_pack", False)):
        steps["ab_pack"] = _run_auto_step("ab_pack", AB_PACK_SCRIPT, ["-InputPath", run_path])
    else:
        steps["ab_pack"] = {"ok": False, "warning": "disabled"}

    if bool(config.get("auto_title_score", False)):
        titles_file = (latest_pipe / "titles.json").resolve(strict=False)
        if titles_file.exists():
            steps["title_score"] = _run_auto_step("title_score", TITLE_SCORE_SCRIPT, ["-InputPath", str(titles_file)])
        else:
            steps["title_score"] = {"ok": False, "warning": "titles_missing", "path": str(titles_file)}
            _append_log("auto_step_warning", steps["title_score"])
    else:
        steps["title_score"] = {"ok": False, "warning": "disabled"}

    return {"pipeline_run": run_path, "steps": steps}


def _latest_dir(root: Path, prefix: str, since_ts: float) -> Path | None:
    if not root.exists() or not root.is_dir():
        return None
    rows = [p for p in root.iterdir() if p.is_dir() and p.name.startswith(prefix)]
    if not rows:
        return None
    rows.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for row in rows:
        if row.stat().st_mtime >= since_ts - 2:
            return row
    return rows[0]


def _topic_folder(output_root: Path, topic: str) -> Path:
    stamp = _now().strftime("%Y%m%d-%H%M")
    base = output_root / f"TOPIC-{stamp}_{slugify_topic(topic)}"
    if not base.exists():
        return base
    idx = 2
    while True:
        candidate = output_root / f"TOPIC-{stamp}_{slugify_topic(topic)}-{idx}"
        if not candidate.exists():
            return candidate
        idx += 1


def _write_index(output_root: Path) -> Path:
    runs = [p for p in output_root.iterdir() if p.is_dir() and p.name.startswith("TOPIC-")]
    runs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    lines = ["# Topic Runs Index", ""]
    for run in runs:
        kpi = _read_json(run / "kpi_score.json", {})
        score = "n/a"
        status = "unknown"
        if isinstance(kpi, dict):
            raw_score = kpi.get("score_0_100")
            if isinstance(raw_score, int):
                score = str(raw_score)
            status = str(kpi.get("status", status))
        lines.append(f"- {run.name}")
        lines.append(f"  - {run}")
        lines.append(f"  - score: {score}")
        lines.append(f"  - status: {status}")
    idx = output_root / "INDEX.md"
    _write_text(idx, "\n".join(lines) + "\n")
    return idx


def run_topics() -> dict[str, Any]:
    config = _read_json(CONFIG_FILE, {})
    if not isinstance(config, dict):
        raise ValueError("Invalid orchestrator config")

    _preflight(config)
    _write_run_state("running")
    _append_log("run_started", {"run_id": CURRENT_RUN_ID, "pid": os.getpid()})
    output_root = (ROOT / str(config.get("output_root", "04_OUTPUT\\topic_runs"))).resolve(strict=False)
    cf_root = (ROOT / str(config.get("content_factory_runs_root", "04_OUTPUT\\content_factory_runs"))).resolve(strict=False)
    pipe_root = (ROOT / "04_OUTPUT" / "pipeline_runs").resolve(strict=False)

    topics = config.get("topics", []) if isinstance(config, dict) else []
    if not isinstance(topics, list):
        topics = []

    results: list[dict[str, Any]] = []
    for topic in [str(t).strip() for t in topics if str(t).strip()]:
        topic_dir = _topic_folder(output_root, topic).resolve(strict=False)
        if not _within(topic_dir, output_root):
            raise PermissionError("Refusing to write outside 04_OUTPUT\\topic_runs")
        topic_dir.mkdir(parents=True, exist_ok=False)

        should_cancel, requested_at = _cancel_requested()
        if should_cancel:
            _write_abort_summary(topic_dir, topic, "before_topic")
            _append_log(
                "run_cancelled",
                {"run_id": CURRENT_RUN_ID, "topic": topic, "stage": "before_topic", "requested_at": requested_at},
            )
            _write_json(
                topic_dir / "paths.json",
                {
                    "topic": topic,
                    "slug": slugify_topic(topic),
                    "time": _iso_now(),
                    "cancelled": True,
                    "stage": "before_topic",
                    "run_id": CURRENT_RUN_ID,
                },
            )
            kpi = _compute_topic_kpi_safe(topic_dir, "cancelled")
            results.append(
                {
                    "topic": topic,
                    "topic_dir": str(topic_dir),
                    "ok": False,
                    "cancelled": True,
                    "score_0_100": int(kpi.get("score_0_100", 0)),
                }
            )
            _write_run_state("cancelled", {"finished_at": _iso_now(), "current_topic": topic})
            break

        start_ts = _now().timestamp()
        cmd_result = _run_command(topic, config)

        latest_cf = _latest_dir(cf_root, "CF-", start_ts)
        latest_pipe = _latest_dir(pipe_root, "RUN-", start_ts)
        auto_steps = _run_auto_packs(config, latest_pipe)

        paths_payload = {
            "topic": topic,
            "slug": slugify_topic(topic),
            "time": _iso_now(),
            "content_factory_run": str(latest_cf) if latest_cf else "",
            "pipeline_run": str(latest_pipe) if latest_pipe else "",
            "command": cmd_result,
            "run_id": CURRENT_RUN_ID,
            "auto_steps": auto_steps,
        }
        _write_json(topic_dir / "paths.json", paths_payload)
        _append_log("topic_run", {"topic": topic, "topic_dir": str(topic_dir), "ok": cmd_result.get("ok", False)})

        should_cancel, requested_at = _cancel_requested()
        if should_cancel:
            _write_abort_summary(topic_dir, topic, "after_command")
            _append_log(
                "run_cancelled",
                {"run_id": CURRENT_RUN_ID, "topic": topic, "stage": "after_command", "requested_at": requested_at},
            )
            kpi = _compute_topic_kpi_safe(topic_dir, "cancelled")
            results.append(
                {
                    "topic": topic,
                    "topic_dir": str(topic_dir),
                    "ok": False,
                    "cancelled": True,
                    "score_0_100": int(kpi.get("score_0_100", 0)),
                }
            )
            _write_run_state("cancelled", {"finished_at": _iso_now(), "current_topic": topic})
            break

        kpi = _compute_topic_kpi_safe(topic_dir, "completed" if bool(cmd_result.get("ok", False)) else "failed")
        results.append(
            {
                "topic": topic,
                "topic_dir": str(topic_dir),
                "ok": cmd_result.get("ok", False),
                "cancelled": False,
                "score_0_100": int(kpi.get("score_0_100", 0)),
            }
        )

    index_path = _write_index(output_root)
    cancelled = any(bool(row.get("cancelled", False)) for row in results)
    final = {
        "ok": not cancelled,
        "status": "cancelled" if cancelled else "completed",
        "run_id": CURRENT_RUN_ID,
        "topics_total": len(results),
        "results": results,
        "index_path": str(index_path),
    }
    _append_log("run_complete", final)
    _write_run_state("cancelled" if cancelled else "completed", {"finished_at": _iso_now(), "index_path": str(index_path)})
    return final


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Topic Orchestrator v1")
    _ = parser.parse_args()

    try:
        result = run_topics()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        payload = {"ok": False, "error": str(exc)}
        _append_log("run_failed", payload)
        _write_run_state("failed", {"finished_at": _iso_now(), "error": str(exc)})
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
