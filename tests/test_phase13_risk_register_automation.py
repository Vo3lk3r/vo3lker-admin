from __future__ import annotations

import json
from pathlib import Path

from tools import phase13_risk_register_automation


def _write_risk_md(path: Path, rows: list[str]) -> None:
    body = [
        "# phase12_RISK_REGISTER_2026-03-01.md",
        "",
        "Status: ACTIVE",
        "Datum: 2026-03-01",
        "Scope: test",
        "",
        "| ID | Risiko | Evidenz | Impact | Eintritt | Prioritaet | Massnahme | Owner | Zieltermin | Status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    body.extend(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(body) + "\n", encoding="utf-8")


def test_phase13_risk_register_automation_pass_with_warn(tmp_path: Path) -> None:
    risk_md = tmp_path / "docs/runbooks/PHASE12_RISK_REGISTER_2026-03-01.md"
    _write_risk_md(
        risk_md,
        [
            "| R-001 | warn due soon | `x.json` | Medium | Medium | MED | n/a | Ops | 2026-03-08 | Open |",
            "| R-002 | healthy | `x.json` | Low | Low | LOW | n/a | Ops | 2026-04-01 | Open |",
        ],
    )
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    rc = phase13_risk_register_automation.main(
        [
            "--risk-md",
            str(risk_md),
            "--today",
            "2026-03-01",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
        ]
    )
    assert rc == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["signals"]["triage_consistency"]["status"] == "pass"
    assert report["signals"]["aging_alerts"]["status"] == "partial"
    assert report["signals"]["exit_indicators"]["status"] == "pass"


def test_phase13_risk_register_automation_strict_fails_on_triage_mismatch(tmp_path: Path) -> None:
    risk_md = tmp_path / "docs/runbooks/PHASE12_RISK_REGISTER_2026-03-01.md"
    _write_risk_md(
        risk_md,
        [
            "| R-101 | wrong priority | `x.json` | High | High | MED | n/a | Ops | 2026-03-20 | Open |",
        ],
    )
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    rc = phase13_risk_register_automation.main(
        [
            "--risk-md",
            str(risk_md),
            "--today",
            "2026-03-01",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert rc == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["signals"]["triage_consistency"]["status"] == "fail"
    assert report["signals"]["triage_consistency"]["details"]["mismatch_count"] == 1


def test_phase13_risk_register_automation_strict_fails_open_high_without_exception(tmp_path: Path) -> None:
    risk_md = tmp_path / "docs/runbooks/PHASE12_RISK_REGISTER_2026-03-01.md"
    _write_risk_md(
        risk_md,
        [
            "| R-201 | open high no exception | `x.json` | High | High | HIGH | mitigation | Ops | 2026-03-20 | Open |",
        ],
    )
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    rc = phase13_risk_register_automation.main(
        [
            "--risk-md",
            str(risk_md),
            "--today",
            "2026-03-01",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert rc == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["signals"]["exit_indicators"]["status"] == "fail"
    assert report["signals"]["exit_indicators"]["details"]["open_high_without_exception_count"] == 1


