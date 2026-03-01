# Tools Smoke Check (2026-03-01)

- PASS: 25
- FAIL: 0
- MISSING: 0

| Type | Script | Check | Exit | Result | Note |
|---|---|---|---:|---|---|
| python | tools/validate_gate_matrix.py | --help | 0 | PASS | usage: validate_gate_matrix.py [-h] [--matrix MATRIX] |
| python | tools/validate_events.py | --help | 0 | PASS | C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\tools\validate_events.py:12: DeprecationWarning: jsonschema.RefResolver is deprecated as of v4.18.0, in favor of the https://github.com/python-jsonschema/referencing library, which provides more compliant referencing behavior as well as more flexible APIs for customization. A future release will remove RefResolver. Please file a feature request (on referencing) if you are missing an API for the kind of customization you need. |
| python | tools/build_kpi_snapshot.py | --help | 0 | PASS | usage: build_kpi_snapshot.py [-h] [--data-dir DATA_DIR] |
| python | tools/render_scorecard.py | --help | 0 | PASS | usage: render_scorecard.py [-h] [--input INPUT] [--out OUT] |
| python | tools/render_leadership_update.py | --help | 0 | PASS | usage: render_leadership_update.py [-h] [--input INPUT] [--out OUT] |
| python | tools/docs_drift_check.py | --help | 0 | PASS | usage: docs_drift_check.py [-h] [--map MAP] [--base BASE] [--head HEAD] |
| python | tools/test_impact.py | --help | 0 | PASS | usage: test_impact.py [-h] [--base BASE] [--head HEAD] [--output OUTPUT] |
| python | tools/report_retention.py | --help | 0 | PASS | usage: report_retention.py [-h] [--root ROOT] [--keep-days KEEP_DAYS] |
| python | tools/security_e2e_smoke.py | --help | 0 | PASS | No staged files. |
| python | tools/release_readiness.py | --help | 0 | PASS | usage: release_readiness.py [-h] [--kpi KPI] [--governance GOVERNANCE] |
| python | tools/governance_decision_tiers.py | --help | 0 | PASS | usage: governance_decision_tiers.py [-h] [--ledger LEDGER] [--rules RULES] |
| python | tools/duplicate_script_audit.py | --help | 0 | PASS | usage: duplicate_script_audit.py [-h] [--root ROOT] [--out OUT] |
| python | tools/workflow_generator.py | --help | 0 | PASS | usage: workflow_generator.py [-h] [--config CONFIG] [--out-dir OUT_DIR] |
| python | tools/phase_consolidated_runner.py | --help | 0 | PASS | usage: phase_consolidated_runner.py [-h] --phase PHASE |
| python | tools/decision_ledger_guard.py | --help | 0 | PASS | usage: decision_ledger_guard.py [-h] [--base BASE] [--head HEAD] |
| python | tools/emit_ci_event.py | --help | 0 | PASS | usage: emit_ci_event.py [-h] [--event-type EVENT_TYPE] |
| python | tools/quality_gate_go_no_go.py | --help | 0 | PASS | usage: quality_gate_go_no_go.py [-h] [--quality-gate QUALITY_GATE] |
| python | tools/activate_hardened_strict.py | --help | 0 | PASS | usage: activate_hardened_strict.py [-h] [--base BASE] [--head HEAD] |
| python | tools/apply_check_profile.py | --help | 0 | PASS | usage: apply_check_profile.py [-h] [--profiles PROFILES] [--source SOURCE] |
| python | tools/branch_protection_report.py | --help | 0 | PASS | usage: branch_protection_report.py [-h] [--policy POLICY] [--profile PROFILE] |
| powershell | tools/release_readiness.ps1 | parse | 0 | PASS | syntax parse ok |
| powershell | tools/activate_hardened_strict.ps1 | parse | 0 | PASS | syntax parse ok |
| powershell | tools/launch_quality_gate_go_live.ps1 | parse | 0 | PASS | syntax parse ok |
| powershell | tools/make_weekly_reports.ps1 | parse | 0 | PASS | syntax parse ok |
| powershell | tools/cleanup_temp_artifacts.ps1 | parse | 0 | PASS | syntax parse ok |
