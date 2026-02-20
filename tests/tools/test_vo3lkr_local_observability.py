from __future__ import annotations

import json
from pathlib import Path

from vo3lkr_local_system.src.jobs.observability import run_job_once


def _write_yaml(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_observability_writes_snapshot_summary_and_incident_template(tmp_path: Path) -> None:
    base = tmp_path / "vo3lkr_local_system"
    logs = base / "logs"
    (logs / "metrics").mkdir(parents=True, exist_ok=True)
    (logs / "errors").mkdir(parents=True, exist_ok=True)
    (logs / "audit").mkdir(parents=True, exist_ok=True)
    (base / "config").mkdir(parents=True, exist_ok=True)

    _write_yaml(
        base / "config/paths.yml",
        f"""version: 1
paths:
  logs: "{logs.as_posix()}"
""",
    )
    (logs / "metrics/scheduler_heartbeat.json").write_text(
        json.dumps({"ts": 1, "cycle": 2, "enabled_jobs": ["observability"]}),
        encoding="utf-8",
    )
    (logs / "audit/repo_health_last.json").write_text(
        json.dumps(
            {
                "ok": False,
                "requires_manual_gate": True,
                "guardian_status": {"blocker": ["x"], "secret_findings_count": 1},
            }
        ),
        encoding="utf-8",
    )
    (logs / "errors/a.log").write_text("x", encoding="utf-8")
    (logs / "errors/b.log").write_text("y", encoding="utf-8")

    out = run_job_once(base)
    assert out["job"] == "observability"
    assert out["error_log_count"] == 2
    assert Path(out["snapshot"]).exists()
    assert Path(out["error_summary"]).exists()
    assert Path(out["incident_template"]).exists()
    snap = json.loads(Path(out["snapshot"]).read_text(encoding="utf-8"))
    assert snap["repo_health"]["blockers"] == ["x"]
    assert snap["repo_health"]["secret_findings"] == 1
