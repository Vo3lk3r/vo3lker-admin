"""Inbox triage job for local-first task routing."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import yaml

from vo3lkr_local_system.src.router.router import audit_log, decide


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _task_id_for(path: Path) -> str:
    now = int(time.time())
    suffix = hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:8]
    stem = path.stem.replace(" ", "_")[:40]
    return f"task-{now}-{stem}-{suffix}"


def _load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"processed": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"processed": {}}
    if not isinstance(data, dict):
        return {"processed": {}}
    data.setdefault("processed", {})
    return data


def _save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _signature(p: Path) -> str:
    st = p.stat()
    return f"{int(st.st_mtime)}:{st.st_size}"


def run_job_once(base_dir: Path = Path("vo3lkr_local_system")) -> dict[str, Any]:
    cfg_dir = base_dir / "config"
    paths = _load_yaml(cfg_dir / "paths.yml").get("paths", {})

    inbox_dir = Path(paths.get("inbox", str(base_dir / "inbox")))
    out_root = Path(paths.get("out_root", str(base_dir / "out")))
    manual_review_root = Path(paths.get("manual_review", str(base_dir / "out/_MANUAL_REVIEW")))
    audit_dir = Path(paths.get("logs", str(base_dir / "logs"))) / "audit"
    state_path = Path(paths.get("logs", str(base_dir / "logs"))) / "metrics" / "inbox_triage_state.json"
    ssot_tasklog = out_root / "ssot_tasklog.jsonl"

    inbox_dir.mkdir(parents=True, exist_ok=True)
    out_root.mkdir(parents=True, exist_ok=True)
    manual_review_root.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)
    ssot_tasklog.parent.mkdir(parents=True, exist_ok=True)

    state = _load_state(state_path)
    processed: dict[str, str] = state.get("processed", {})

    scanned = 0
    routed = 0
    manual = 0
    skipped = 0

    for p in sorted(x for x in inbox_dir.rglob("*") if x.is_file()):
        scanned += 1
        rel = p.as_posix()
        sig = _signature(p)
        if processed.get(rel) == sig:
            skipped += 1
            continue

        text = p.read_text(encoding="utf-8", errors="ignore")
        task_id = _task_id_for(p)
        decision = decide(task_id, text, rel, cfg_dir)
        audit_log(decision, audit_dir)

        record = {
            "task_id": task_id,
            "path": rel,
            "route": decision.route,
            "risks": decision.risks,
            "required_manual_gate": decision.required_manual_gate,
            "ts": int(time.time()),
        }
        with ssot_tasklog.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

        if decision.required_manual_gate:
            manual += 1
            gate_dir = manual_review_root / task_id
            gate_dir.mkdir(parents=True, exist_ok=True)
            (gate_dir / "APPROVE.txt").write_text("PENDING\n", encoding="utf-8")
            (gate_dir / "TASK.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

        processed[rel] = sig
        routed += 1

    state["processed"] = processed
    state["last_run_ts"] = int(time.time())
    _save_state(state_path, state)

    return {
        "job": "inbox_triage",
        "scanned": scanned,
        "routed": routed,
        "manual_gate": manual,
        "skipped_cached": skipped,
        "ssot_tasklog": ssot_tasklog.as_posix(),
    }
