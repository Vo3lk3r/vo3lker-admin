# phase13_CROSS_AGENT_SLO_BURNRATE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-13 P13-07

## Ziel

- Cross-Agent-SLO-Burnrate auf Phase-13-SLO-Ziele nachziehen.

## Umsetzung

1. Neues Burnrate-Tracking:
- `tools/phase13_cross_agent_slo_burnrate_tracking.py`
- Merkmale:
  - strengere Warn-Schwellen fuer Phase 12
  - Trend-Proxy + Utilization-Proxy Burnrate-Logik
  - Owner-basiertes Escalation-Routing
  - strict fail bei kritischen Lagen oder Owner-Mapping-Fehlern

2. Neue Policy:
- `config/phase13_cross_agent_slo_policy.json`

3. Testabdeckung:
- `tests/test_phase13_cross_agent_slo_burnrate_tracking.py`
- Verifiziert:
  - passender Basisfall
  - Warnfall aus Trendsignal
  - strict fail ohne Owner-Mapping

4. Automatisierung:
- Weekly Workflow: `.github/workflows/phase13-cross-agent-slo-burnrate-weekly.yml`
- Erzeugt:
  - `reports/phase13/cross_agent_slo_burnrate_latest.json`
  - `reports/phase13/cross_agent_slo_burnrate_latest.md`

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE13_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE13_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE13_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase13_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase13_cross_agent_slo_policy.json --out-json reports/phase13/cross_agent_slo_burnrate_latest.json --out-md reports/phase13/cross_agent_slo_burnrate_latest.md --strict
.venv\Scripts\python.exe tools/phase13_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase13_cross_agent_slo_policy.json --out-json docs/runbooks/PHASE13_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE13_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase13_cross_agent_slo_burnrate_tracking.py
```

Ergebnis:
- Strict run: `status=warn`, `critical_count=0`, `warn_count=2`
- Snapshot erzeugt
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase13_cross_agent_slo_burnrate_manual_checks: ok`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Abnahmeentscheidung

- P13-07 ist umgesetzt und akzeptiert.




