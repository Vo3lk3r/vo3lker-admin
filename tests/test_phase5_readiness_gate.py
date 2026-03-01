from __future__ import annotations

import json
from pathlib import Path

from tools import phase5_readiness_gate


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _seed_required_files(root: Path) -> None:
    required = [
        "docs/runbooks/PHASE5_KICKOFF_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_EVAL_PASSRATE_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_SEMANTIC_ROBUSTNESS_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_EVALUATOR_PROFILE_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_VERIFY_EVAL_FEEDBACK_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_MULTICONTAINER_TRACE_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_AGENT_TEST_SUITE_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_CHAOS_RESILIENCE_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_ACCEPTANCE_2026-03-01.md",
        "docs/runbooks/PHASE5_READINESS_REPORT_2026-03-01.md",
        "docs/runbooks/PHASE6_ENTRY_CRITERIA_2026-03-01.md",
    ]
    for rel in required:
        _write_text(root / rel, "ok")


def test_readiness_gate_passes_when_all_evidence_present(tmp_path: Path) -> None:
    _seed_required_files(tmp_path)
    _write_text(
        tmp_path / "governance/decisions.jsonl",
        json.dumps({"id": "DEC-2026-03-01-019"}) + "\n",
    )

    result = phase5_readiness_gate.run_gate(
        repo_root=tmp_path,
        required_decision_id="DEC-2026-03-01-019",
    )

    assert result["status"] == "PASS"
    assert result["fail_count"] == 0


def test_readiness_gate_fails_without_required_decision(tmp_path: Path) -> None:
    _seed_required_files(tmp_path)
    _write_text(
        tmp_path / "governance/decisions.jsonl",
        json.dumps({"id": "DEC-2026-03-01-018"}) + "\n",
    )

    result = phase5_readiness_gate.run_gate(
        repo_root=tmp_path,
        required_decision_id="DEC-2026-03-01-019",
    )

    assert result["status"] == "FAIL"
    assert result["fail_count"] == 1
