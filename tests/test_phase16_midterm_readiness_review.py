from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from tools import phase16_midterm_readiness_review as review


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _new_test_root() -> Path:
    root = Path('.pytest_tmp_p1609_cases') / f"case_{uuid.uuid4().hex}"
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_phase16_midterm_review_go_with_risks() -> None:
    root = _new_test_root()
    try:
        governance = root / "governance.json"
        risk_automation = root / "risk_automation.json"
        incident = root / "incident.json"
        lifecycle = root / "lifecycle.json"
        slo = root / "slo.json"
        compliance = root / "compliance.json"
        ledger = root / "decisions.jsonl"
        out_json = root / "review.json"
        out_md = root / "review.md"
        risk_md = root / "risk.md"

        _write_json(governance, {"overall_status": "partial"})
        _write_json(risk_automation, {"overall_status": "pass"})
        _write_json(incident, {"status": "PASS"})
        _write_json(lifecycle, {"valid": True})
        _write_json(slo, {"status": "warn"})
        _write_json(compliance, {"status": "PASS"})
        _write_text(ledger, json.dumps({"id": "DEC-2026-03-07-146"}) + "\n")

        rc = review.main(
            [
                "--governance-json", str(governance),
                "--risk-automation-json", str(risk_automation),
                "--incident-monthly-json", str(incident),
                "--lifecycle-json", str(lifecycle),
                "--cross-agent-slo-json", str(slo),
                "--compliance-pack-json", str(compliance),
                "--decision-ledger", str(ledger),
                "--required-decision-id", "DEC-2026-03-07-146",
                "--out-review-json", str(out_json),
                "--out-review-md", str(out_md),
                "--out-risk-md", str(risk_md),
                "--strict",
            ]
        )
        assert rc == 0
        data = json.loads(out_json.read_text(encoding="utf-8"))
        assert data["overall_decision"] == "GO_WITH_RISKS"
        assert data["risk_count"] >= 1
        assert risk_md.exists()
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase16_midterm_review_no_go_on_blocking_fail() -> None:
    root = _new_test_root()
    try:
        governance = root / "governance.json"
        risk_automation = root / "risk_automation.json"
        incident = root / "incident.json"
        lifecycle = root / "lifecycle.json"
        slo = root / "slo.json"
        compliance = root / "compliance.json"
        ledger = root / "decisions.jsonl"
        out_json = root / "review.json"
        out_md = root / "review.md"
        risk_md = root / "risk.md"

        _write_json(governance, {"overall_status": "fail"})
        _write_json(risk_automation, {"overall_status": "fail"})
        _write_json(incident, {"status": "FAIL"})
        _write_json(lifecycle, {"valid": False})
        _write_json(slo, {"status": "fail"})
        _write_json(compliance, {"status": "FAIL"})
        _write_text(ledger, json.dumps({"id": "DEC-2026-03-07-146"}) + "\n")

        rc = review.main(
            [
                "--governance-json", str(governance),
                "--risk-automation-json", str(risk_automation),
                "--incident-monthly-json", str(incident),
                "--lifecycle-json", str(lifecycle),
                "--cross-agent-slo-json", str(slo),
                "--compliance-pack-json", str(compliance),
                "--decision-ledger", str(ledger),
                "--required-decision-id", "DEC-2026-03-07-146",
                "--out-review-json", str(out_json),
                "--out-review-md", str(out_md),
                "--out-risk-md", str(risk_md),
                "--strict",
            ]
        )
        assert rc == 10
        data = json.loads(out_json.read_text(encoding="utf-8"))
        assert data["overall_decision"] == "NO_GO"
        assert data["blocking_fail_count"] >= 1
    finally:
        shutil.rmtree(root, ignore_errors=True)
