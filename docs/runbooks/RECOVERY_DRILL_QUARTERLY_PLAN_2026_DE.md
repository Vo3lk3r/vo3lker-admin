# RECOVERY_DRILL_QUARTERLY_PLAN_2026_DE.md

Status: Active  
Datum: 2026-03-01  
Scope: Phase-4 P4-06

## Ziel

- Recovery-Drills quartalsweise verbindlich planen.
- Drill-Evidenz reproduzierbar in `reports/phase4/recovery_drills/` protokollieren.

## Automatisierung

- Workflow: `.github/workflows/recovery-drill-quarterly.yml`
- Trigger:
  - `schedule`: `20 3 1 1,4,7,10 *` (UTC)
  - `workflow_dispatch`
- Drill-Runner:
  - `python tools/phase4_recovery_drill.py --label quarterly --include-smoke --strict`

## Quartals-Termine 2026 (UTC)

1. Q2-Drill: `2026-04-01 03:20 UTC`
2. Q3-Drill: `2026-07-01 03:20 UTC`
3. Q4-Drill: `2026-10-01 03:20 UTC`

Hinweis:
- Q1-Planung wurde am `2026-03-01` manuell initialisiert (Phase-4 Implementierungsfenster).

## Mindestumfang je Drill

1. `pwsh ./vo3lkr.ps1 doctor`
2. `pwsh ./vo3lkr.ps1 automations-manager:doctor`
3. `pwsh ./vo3lkr.ps1 paths`
4. `pwsh ./vo3lkr.ps1 cleanup -Plan`
5. `pwsh ./vo3lkr.ps1 verify -Smoke -SkipStatepack`

## Exit-Kriterien

- Drill-Report `status=PASS`
- `fail_count=0`
- Reports + Logs in `reports/phase4/recovery_drills/<timestamp>__quarterly/`

## Evidence-Pfade

- `reports/phase4/recovery_drills/*/summary.json`
- `reports/phase4/recovery_drills/*/summary.md`
- `docs/runbooks/INCIDENT_RECOVERY_ROLLBACK_RUNBOOK_DE.md`
