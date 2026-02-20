from __future__ import annotations

import json
from pathlib import Path

from vo3lkr_local_system.src.jobs.repo_health import run_job_once


def _write_yaml(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_repo_health_writes_audit_and_manual_gate_on_blockers(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    base = repo / "vo3lkr_local_system"
    (repo / "tools/gitguardian_autopilot").mkdir(parents=True, exist_ok=True)
    (repo / "logs/gitguardian_autopilot/status").mkdir(parents=True, exist_ok=True)
    (base / "config").mkdir(parents=True, exist_ok=True)

    _write_yaml(
        base / "config/paths.yml",
        f"""version: 1
paths:
  inbox: "{(base / 'inbox').as_posix()}"
  out_root: "{(base / 'out').as_posix()}"
  manual_review: "{(base / 'out/_MANUAL_REVIEW').as_posix()}"
  publish_ready: "{(base / 'out/_PUBLISH_READY').as_posix()}"
  archive: "{(base / 'out/_ARCHIVE').as_posix()}"
  logs: "{(base / 'logs').as_posix()}"
""",
    )

    status_path = repo / "logs/gitguardian_autopilot/status" / f"{__import__('time').strftime('%Y-%m-%d')}__status.json"
    status_path.write_text(
        json.dumps(
            {
                "modus": "plan",
                "ergebnis": "blockiert",
                "risiko": "HIGH",
                "planung": {"blocker": ["Denied-Glob Treffer"]},
                "secret_findings": [{"pfad": "x", "treffer": "abc*****"}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "vo3lkr_local_system.src.jobs.repo_health._run_cmd",
        lambda args, cwd: {"cmd": args, "code": 0, "ok": True, "duration_ms": 1, "stdout": "", "stderr": ""},
    )

    out = run_job_once(base_dir=base, repo_root=repo)
    assert out["ok"] is True
    assert out["requires_manual_gate"] is True
    assert out["blockers"] == 1
    assert out["secret_findings"] == 1
    assert Path(out["audit_file"]).exists()
    assert out["manual_review_dir"] and Path(out["manual_review_dir"]).exists()
