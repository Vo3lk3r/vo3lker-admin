from __future__ import annotations

import json
from pathlib import Path

from vo3lkr_local_system.src.jobs.inbox_triage import run_job_once


def _write_yaml(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_inbox_triage_writes_tasklog_and_manual_gate(tmp_path: Path) -> None:
    base = tmp_path / "vo3lkr_local_system"
    inbox = base / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "a.txt").write_text("Bitte YouTube publish vorbereiten", encoding="utf-8")
    (inbox / "b.txt").write_text("lokale notiz ohne risiko", encoding="utf-8")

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
    _write_yaml(
        base / "config/router_rules.yml",
        """version: 1
risk_triggers:
  public: ["youtube", "publish"]
""",
    )
    _write_yaml(
        base / "config/publish_policy.yml",
        """version: 1
blocklisted_paths: []
blocklisted_extensions: []
""",
    )

    out = run_job_once(base)
    assert out["routed"] == 2
    assert out["manual_gate"] == 1
    tasklog = base / "out/ssot_tasklog.jsonl"
    assert tasklog.exists()
    lines = [json.loads(x) for x in tasklog.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(lines) == 2
    manual_dirs = list((base / "out/_MANUAL_REVIEW").glob("*/APPROVE.txt"))
    assert len(manual_dirs) == 1

    out2 = run_job_once(base)
    assert out2["routed"] == 0
    assert out2["skipped_cached"] == 2
