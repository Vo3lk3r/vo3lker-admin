# PHASE7_CROSS_AGENT_SLO_TRACKING_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-7 P7-07

## Ziel

- Cross-Agent-SLO-Tracking mit Owner-Zuordnung und Eskalationspfaden als reproduzierbare Governance-Automation bereitstellen.

## Umsetzung

1. Neues Tracking-Tool:
- `tools/phase7_cross_agent_slo_tracking.py`
- Aggregiert:
  - Agent-Budget-Snapshot (`checks`)
  - Trend-Alerts pro Agent
  - Owner-/Channel-Policy
- Liefert:
  - Agent-Level (`ok|warn|critical`)
  - Eskalationsliste mit Route je Agent
  - Findings fuer fehlende Owner-Mappings

2. Policy:
- `config/phase7_cross_agent_slo_policy.json`
- Enthaelt:
  - Warn-/Kritisch-Schwellen
  - Owner + Primary/Escalation Channel je Agent

3. Testabdeckung:
- `tests/test_phase7_cross_agent_slo_tracking.py`
- Verifiziert:
  - pass-Pfad
  - warn + Eskalationseintrag
  - strict fail bei fehlendem Owner-Mapping

4. Automatisierung:
- Weekly Workflow: `.github/workflows/phase7-cross-agent-slo-weekly.yml`
- Erzeugt `reports/phase7/cross_agent_slo_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE7_CROSS_AGENT_SLO_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_CROSS_AGENT_SLO_TRACKING_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase7_cross_agent_slo_tracking.py --snapshot-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase7_cross_agent_slo_policy.json --out-json reports/phase7/cross_agent_slo_latest.json --out-md reports/phase7/cross_agent_slo_latest.md --strict
.venv\Scripts\python.exe tools/phase7_cross_agent_slo_tracking.py --snapshot-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --trend-alert-json docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json --policy-json config/phase7_cross_agent_slo_policy.json --out-json docs/runbooks/PHASE7_CROSS_AGENT_SLO_SNAPSHOT_2026-03-01.json --out-md reports/phase7/cross_agent_slo_latest.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase7_cross_agent_slo_tracking.py --basetemp tmp_pytest_p707_local
```

Ergebnis:
- Strict run: `status=warn`, `critical_count=0`, `warn_count=1`, `error_count=0`
- Snapshot erzeugt: `status=warn`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase7_cross_agent_slo_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Evidenz

- `tools/phase7_cross_agent_slo_tracking.py`
- `config/phase7_cross_agent_slo_policy.json`
- `tests/test_phase7_cross_agent_slo_tracking.py`
- `.github/workflows/phase7-cross-agent-slo-weekly.yml`
- `reports/phase7/cross_agent_slo_latest.json`
- `reports/phase7/cross_agent_slo_latest.md`
- `docs/runbooks/PHASE7_CROSS_AGENT_SLO_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_CROSS_AGENT_SLO_TRACKING_2026-03-01.md`

## Abnahmeentscheidung

- P7-07 ist umgesetzt und akzeptiert.
