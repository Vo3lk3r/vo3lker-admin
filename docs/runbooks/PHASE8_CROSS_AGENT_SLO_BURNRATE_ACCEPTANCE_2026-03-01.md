# PHASE8_CROSS_AGENT_SLO_BURNRATE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-8 P8-07

## Ziel

- Cross-Agent-SLO-Tracking um SLO-Burnrate-Signale erweitern.

## Umsetzung

1. Neues Burnrate-Tracking-Tool:
- `tools/phase8_cross_agent_slo_burnrate_tracking.py`
- Aggregiert:
  - Agent-Budget-Snapshot (`checks`)
  - Trend-Alerts pro Agent
  - Burnrate-/Owner-Policy
- Liefert:
  - Agent-Level (`ok|warn|critical`)
  - Burnrate-Level + numerischen Burnrate-Wert je Agent
  - Eskalationsliste mit Route je Agent
  - Findings fuer fehlende Owner-Mappings

2. Policy:
- `config/phase8_cross_agent_slo_policy.json`
- Enthaelt:
  - Warn-/Kritisch-Schwellen fuer Duration/Retry
  - Burnrate-Schwellen (`burn_rate_warn`, `burn_rate_critical`)
  - Owner + Primary/Escalation Channel je Agent

3. Testabdeckung:
- `tests/test_phase8_cross_agent_slo_burnrate_tracking.py`
- Verifiziert:
  - pass-Pfad
  - warn-Pfad mit Burnrate-Signal aus Trend
  - strict fail bei fehlendem Owner-Mapping

4. Automatisierung:
- Weekly Workflow: `.github/workflows/phase8-cross-agent-slo-burnrate-weekly.yml`
- Erzeugt:
  - `reports/phase8/cross_agent_slo_burnrate_latest.json`
  - `reports/phase8/cross_agent_slo_burnrate_latest.md`

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE8_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase8_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase8_cross_agent_slo_policy.json --out-json reports/phase8/cross_agent_slo_burnrate_latest.json --out-md reports/phase8/cross_agent_slo_burnrate_latest.md --strict
.venv\Scripts\python.exe tools/phase8_cross_agent_slo_burnrate_tracking.py --snapshot-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase8_cross_agent_slo_policy.json --out-json docs/runbooks/PHASE8_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json --out-md reports/phase8/cross_agent_slo_burnrate_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase8_cross_agent_slo_burnrate_tracking.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p807
```

Ergebnis:
- Strict run: `status=warn`, `critical_count=0`, `warn_count=1`, `error_count=0`
- Snapshot erzeugt: `status=warn`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase8_cross_agent_slo_burnrate_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Evidenz

- `tools/phase8_cross_agent_slo_burnrate_tracking.py`
- `config/phase8_cross_agent_slo_policy.json`
- `tests/test_phase8_cross_agent_slo_burnrate_tracking.py`
- `.github/workflows/phase8-cross-agent-slo-burnrate-weekly.yml`
- `reports/phase8/cross_agent_slo_burnrate_latest.json`
- `reports/phase8/cross_agent_slo_burnrate_latest.md`
- `docs/runbooks/PHASE8_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md`

## Abnahmeentscheidung

- P8-07 ist umgesetzt und akzeptiert.
