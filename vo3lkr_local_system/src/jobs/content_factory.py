"""Content factory job creating publish-ready packages from inbox inputs."""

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


def _sig(path: Path) -> str:
    st = path.stat()
    return f"{int(st.st_mtime)}:{st.st_size}"


def _pkg_id(path: Path) -> str:
    ts = int(time.time())
    suffix = hashlib.sha1(path.as_posix().encode("utf-8")).hexdigest()[:8]
    return f"pkg-{ts}-{path.stem[:24]}-{suffix}"


def _make_draft(text: str) -> str:
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    title = lines[0][:90] if lines else "Untitled Draft"
    bullets = lines[1:6] if len(lines) > 1 else ["Kernaussage ergänzen", "CTA ergänzen"]
    out = [
        f"# {title}",
        "",
        "## Kernpunkte",
        *[f"- {b}" for b in bullets],
        "",
        "## CTA",
        "- Nächster klarer Schritt für die Zielgruppe.",
    ]
    return "\n".join(out) + "\n"


def run_job_once(base_dir: Path = Path("vo3lkr_local_system")) -> dict[str, Any]:
    cfg_dir = base_dir / "config"
    paths = _load_yaml(cfg_dir / "paths.yml").get("paths", {})

    inbox_dir = Path(paths.get("inbox", str(base_dir / "inbox")))
    publish_ready_root = Path(paths.get("publish_ready", str(base_dir / "out/_PUBLISH_READY")))
    manual_review_root = Path(paths.get("manual_review", str(base_dir / "out/_MANUAL_REVIEW")))
    logs_root = Path(paths.get("logs", str(base_dir / "logs")))
    audit_dir = logs_root / "audit"
    metrics_dir = logs_root / "metrics"
    state_path = metrics_dir / "content_factory_state.json"

    inbox_dir.mkdir(parents=True, exist_ok=True)
    publish_ready_root.mkdir(parents=True, exist_ok=True)
    manual_review_root.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    state = _load_state(state_path)
    processed: dict[str, str] = state.get("processed", {})

    scanned = 0
    packaged = 0
    manual_gate = 0
    skipped_cached = 0

    for src in sorted(x for x in inbox_dir.rglob("*") if x.is_file()):
        scanned += 1
        rel = src.as_posix()
        sig = _sig(src)
        if processed.get(rel) == sig:
            skipped_cached += 1
            continue

        text = src.read_text(encoding="utf-8", errors="ignore")
        task_id = f"content-{_pkg_id(src)}"
        decision = decide(task_id, text, rel, cfg_dir)
        audit_log(decision, audit_dir)

        pkg_id = _pkg_id(src)
        pkg_dir = publish_ready_root / pkg_id
        pkg_dir.mkdir(parents=True, exist_ok=True)
        draft = _make_draft(text)

        gate = {
            "task_id": task_id,
            "source_path": rel,
            "route": decision.route,
            "risks": decision.risks,
            "required_manual_gate": decision.required_manual_gate,
            "status": "PENDING_MANUAL" if decision.required_manual_gate else "AUTO_READY",
            "ts": int(time.time()),
        }
        (pkg_dir / "SOURCE_PATH.txt").write_text(rel + "\n", encoding="utf-8")
        (pkg_dir / "CONTENT_DRAFT.md").write_text(draft, encoding="utf-8")
        (pkg_dir / "GATE.json").write_text(json.dumps(gate, ensure_ascii=False, indent=2), encoding="utf-8")

        if decision.required_manual_gate:
            manual_gate += 1
            manual_dir = manual_review_root / task_id
            manual_dir.mkdir(parents=True, exist_ok=True)
            (manual_dir / "APPROVE.txt").write_text("PENDING\n", encoding="utf-8")
            (manual_dir / "PACKAGE_PATH.txt").write_text(pkg_dir.as_posix() + "\n", encoding="utf-8")

        processed[rel] = sig
        packaged += 1

    state["processed"] = processed
    state["last_run_ts"] = int(time.time())
    _save_state(state_path, state)

    return {
        "job": "content_factory",
        "scanned": scanned,
        "packaged": packaged,
        "manual_gate": manual_gate,
        "skipped_cached": skipped_cached,
        "publish_ready_root": publish_ready_root.as_posix(),
    }
