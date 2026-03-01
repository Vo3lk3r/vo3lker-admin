from __future__ import annotations

import json
from pathlib import Path

from tools import phase6_incident_comms_pack


def test_incident_pack_generates_outputs(tmp_path: Path) -> None:
    out_json = tmp_path / "pack.json"
    out_md = tmp_path / "pack.md"
    code = phase6_incident_comms_pack.main(
        [
            "--incident-id",
            "INC-2026-03-01-001",
            "--severity",
            "SEV1",
            "--summary",
            "Autopilot queue backlog spike",
            "--impact",
            "Delayed processing for compliance reports",
            "--eta-minutes",
            "20",
            "--channels",
            "ops-bridge,leadership-updates",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
        ]
    )
    assert code == 0
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["incident"]["incident_id"] == "INC-2026-03-01-001"
    assert payload["incident"]["severity"] == "SEV1"
    assert payload["incident"]["eta_minutes"] == 20
    assert payload["incident"]["channels"] == ["ops-bridge", "leadership-updates"]
    assert "INVESTIGATING" in payload["messages"]["ops_initial"]
    assert out_md.exists()


def test_incident_pack_rejects_invalid_severity(tmp_path: Path) -> None:
    out_json = tmp_path / "pack.json"
    out_md = tmp_path / "pack.md"
    try:
        phase6_incident_comms_pack.main(
            [
                "--incident-id",
                "INC-2026-03-01-002",
                "--severity",
                "critical",
                "--summary",
                "x",
                "--impact",
                "y",
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
            ]
        )
    except ValueError as exc:
        assert "severity must be one of" in str(exc)
    else:
        raise AssertionError("Expected ValueError for invalid severity")
