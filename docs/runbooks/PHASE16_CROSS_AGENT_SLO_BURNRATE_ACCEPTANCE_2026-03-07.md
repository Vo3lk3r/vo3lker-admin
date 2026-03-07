# PHASE16_CROSS_AGENT_SLO_BURNRATE_ACCEPTANCE_2026-03-07.md

Status: ACCEPTED  
Datum: 2026-03-07  
Kriterium: Phase-16 P16-07

## Ziel

- Cross-Agent-SLO-Burnrate auf Phase-16-SLO-Ziele nachziehen.

## Umsetzung

1. Burnrate-Tracking:
- `tools/phase16_cross_agent_slo_burnrate_tracking.py`
- bewertet pro Agent:
  - Duration-/Retry-Utilization
  - Trend-Level
  - Burnrate-Level + Overall-Level
  - Owner-basierte Escalation-Route

2. Policy auf Phase-16-Ziele:
- `config/phase16_cross_agent_slo_policy.json`
- Warn-Schwellen fuer Duration/Retry/Burnrate nachgezogen.

3. Testabdeckung:
- `tests/test_phase16_cross_agent_slo_burnrate_tracking.py`
- Verifiziert pass/warn/fail Verhalten inkl. Missing-Owner strict-fail.

4. Automatisierung:
- Weekly Workflow: `.github/workflows/phase16-cross-agent-slo-burnrate-weekly.yml`
- Erzeugt `reports/phase16/cross_agent_slo_burnrate_latest.{json,md}`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase16_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE16_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE16_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase16_cross_agent_slo_policy.json --out-json reports/phase16/cross_agent_slo_burnrate_latest.json --out-md reports/phase16/cross_agent_slo_burnrate_latest.md --strict
.venv\Scripts\python.exe tools/phase16_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE16_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE16_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase16_cross_agent_slo_policy.json --out-json docs/runbooks/PHASE16_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE16_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase16_cross_agent_slo_burnrate_tracking.py
```

Ergebnis:
- strict run: `status=warn` (kein fail)
- snapshot run: `status=warn`
- teststatus: `3 passed`

## Abnahmeentscheidung

- P16-07 ist umgesetzt und akzeptiert.
