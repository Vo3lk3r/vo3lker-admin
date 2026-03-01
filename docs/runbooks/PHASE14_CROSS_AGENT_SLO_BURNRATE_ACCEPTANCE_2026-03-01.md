# phase14_CROSS_AGENT_SLO_BURNRATE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-14 P14-07

## Ziel

- Cross-Agent-SLO-Burnrate auf Phase-14-SLO-Ziele nachziehen.

## Umsetzung

1. Neues Burnrate-Tracking:
- `tools/phase14_cross_agent_slo_burnrate_tracking.py`
- Merkmale:
  - trendgestützte Burnrate-Berechnung (Utilization + Trend)
  - Owner-basiertes Escalation-Routing in Phase-14-Teams
  - strict fail bei kritischen Lagen oder fehlenden Mapping-Entries

2. Neue Policy:
- `config/phase14_cross_agent_slo_policy.json`

3. Testabdeckung:
- `tests/test_phase14_cross_agent_slo_burnrate_tracking.py`
- Verifiziert:
  - passender Basisfall
  - Warnfall aus Trendsignal
  - strict fail ohne Owner-Mapping

4. Automatisierung:
- Weekly Workflow: `.github/workflows/phase14-cross-agent-slo-burnrate-weekly.yml`
- Erzeugt:
  - `reports/phase14/cross_agent_slo_burnrate_latest.json`
  - `reports/phase14/cross_agent_slo_burnrate_latest.md`

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE14_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE14_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE14_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase14_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE14_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE14_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase14_cross_agent_slo_policy.json --out-json reports/phase14/cross_agent_slo_burnrate_latest.json --out-md reports/phase14/cross_agent_slo_burnrate_latest.md --strict
.venv\Scripts\python.exe tools/phase14_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE14_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE14_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase14_cross_agent_slo_policy.json --out-json docs/runbooks/PHASE14_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE14_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase14_cross_agent_slo_burnrate_tracking.py
```

Ergebnis:
- Strict run: `status=warn`, `critical_count=0`, `warn_count=2`
- Snapshot erzeugt mit `critical_count=0`
- Tests verifizieren Warn- und Fail-Logiken.

## Abnahmeentscheidung

- P14-07 ist umgesetzt und akzeptiert.
