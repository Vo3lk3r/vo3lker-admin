from __future__ import annotations

import json
from pathlib import Path

from src.analytics import dashboard_gen


def _prepare_repo_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src" / "analytics").mkdir(parents=True, exist_ok=True)
    (root / "registers").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "metrics").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "evidence").mkdir(parents=True, exist_ok=True)
    (root / "src" / "orchestration" / "workflows").mkdir(parents=True, exist_ok=True)
    return root


def test_generate_dashboard_with_partial_revenue_columns(monkeypatch, tmp_path: Path):
    root = _prepare_repo_root(tmp_path)

    # Revenue intentionally missing ID/Type columns
    (root / "registers" / "revenue_log.csv").write_text(
        "Date,Amount,Currency\n2026-02-10,100,EUR\n2026-02-11,200,USD\n", encoding="utf-8"
    )
    (root / "registers" / "audit_log.csv").write_text(
        "when,what,result\n2026-02-11T10:00:00,deploy,SUCCESS\n", encoding="utf-8"
    )
    (root / "docs" / "metrics" / "benchmarks.yml").write_text("benchmarks: []\n", encoding="utf-8")
    (root / "docs" / "evidence" / "manifest.json").write_text(json.dumps({"artifacts": [{}, {}]}), encoding="utf-8")
    (root / "src" / "orchestration" / "workflows" / "wf.json").write_text(
        json.dumps({"name": "WF", "steps": [{"a": 1}]}), encoding="utf-8"
    )

    monkeypatch.setattr(dashboard_gen, "__file__", str(root / "src" / "analytics" / "dashboard_gen.py"))
    dashboard_gen.generate_dashboard()

    output = root / "REPORTS" / "SYSTEM_DASHBOARD.md"
    assert output.exists()
    text = output.read_text(encoding="utf-8")
    assert "VO3LK3R System Dashboard" in text
    assert "Recent Transactions" in text
    assert "ID: N/A, Type: N/A" in text


def test_generate_dashboard_handles_missing_audit_columns(monkeypatch, tmp_path: Path):
    root = _prepare_repo_root(tmp_path)

    (root / "registers" / "revenue_log.csv").write_text("Amount,Currency\n100,EUR\n", encoding="utf-8")
    (root / "registers" / "audit_log.csv").write_text("foo,bar\n1,2\n", encoding="utf-8")
    (root / "docs" / "metrics" / "benchmarks.yml").write_text(
        "benchmarks:\n  - metric_name: System-Integrity\n    value: 100\n", encoding="utf-8"
    )

    monkeypatch.setattr(dashboard_gen, "__file__", str(root / "src" / "analytics" / "dashboard_gen.py"))
    dashboard_gen.generate_dashboard()
    text = (root / "REPORTS" / "SYSTEM_DASHBOARD.md").read_text(encoding="utf-8")
    assert "Operation Success Rate" in text
    assert "N/A" in text  # activity table fallbacks for missing audit columns


def test_generate_dashboard_workflow_non_list_steps(monkeypatch, tmp_path: Path):
    root = _prepare_repo_root(tmp_path)
    (root / "registers" / "revenue_log.csv").write_text("Amount,Currency\n", encoding="utf-8")
    (root / "registers" / "audit_log.csv").write_text("when,what,result\n", encoding="utf-8")
    (root / "docs" / "metrics" / "benchmarks.yml").write_text("benchmarks: []\n", encoding="utf-8")
    (root / "src" / "orchestration" / "workflows" / "bad.json").write_text(
        json.dumps({"name": "BadWF", "steps": {"a": 1}}), encoding="utf-8"
    )

    monkeypatch.setattr(dashboard_gen, "__file__", str(root / "src" / "analytics" / "dashboard_gen.py"))
    dashboard_gen.generate_dashboard()
    text = (root / "REPORTS" / "SYSTEM_DASHBOARD.md").read_text(encoding="utf-8")
    assert "| BadWF | `bad` | 0 |" in text
