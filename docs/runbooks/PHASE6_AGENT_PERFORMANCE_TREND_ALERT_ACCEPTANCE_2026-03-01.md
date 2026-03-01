# PHASE6_AGENT_PERFORMANCE_TREND_ALERT_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-6 P6-08

## Ziel

- Performance-Budget-Trends pro Agent historisieren und aktive Alert-Schwellen fuer Ops etablieren.

## Umsetzung

1. Trend/Alert-Tool eingefuehrt:
- `tools/phase6_agent_performance_trend_alert.py`
- Funktionen:
  - liest Budget-Snapshot (`checks[]`)
  - schreibt Verlauf append-only nach `JSONL`
  - berechnet Utilization-Ratios pro Agent
  - klassifiziert Alerts (`ok`, `warn`, `critical`)
  - liefert strict fail nur bei `critical`

2. Schwellen-Konfiguration versioniert:
- `config/phase6_agent_performance_alert_thresholds.json`
- Aktive Werte:
  - `duration_warn=0.9`, `duration_critical=1.05`
  - `retry_warn=0.8`, `retry_critical=1.1`

3. Testabdeckung:
- `tests/test_phase6_agent_performance_trend_alert.py`
- Verifiziert:
  - Warn-Alert + History-Append
  - Strict-Fail bei Critical-Alert

4. Weekly Automation:
- `.github/workflows/phase6-agent-performance-trend-weekly.yml`
- Erzeugt:
  - `reports/phase6/agent_performance_budget_trend.jsonl`
  - `reports/phase6/agent_performance_budget_alert_latest.json`
  - `reports/phase6/agent_performance_budget_alert_latest.md`

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json`

## Verifikation

Ausgefuehrt:

```powershell
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase6_agent_performance_trend_alert.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p608_run2
.venv\Scripts\python.exe tools/phase6_agent_performance_trend_alert.py --snapshot-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --thresholds config/phase6_agent_performance_alert_thresholds.json --history-jsonl reports/phase6/agent_performance_budget_trend.jsonl --out-json docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --out-md reports/phase6/agent_performance_budget_alert_latest.md --strict
```

Ergebnis:
- Teststatus: `2 passed`
- Alert-Status: `warn` (kein `critical`, strict pass)
- Trend-Historie wird append-only fortgeschrieben.

## Abnahmeentscheidung

- P6-08 ist umgesetzt und akzeptiert.
