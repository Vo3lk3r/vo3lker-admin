# INCIDENT_RECOVERY_ROLLBACK_RUNBOOK_DE.md

Status: Active  
Datum: 2026-02-28  
Scope: Phase-4 Kriterium #6

## Ziel

Standardisierte Betriebsabläufe fuer Incident Response, Recovery und Rollback im `vo3lkr-setup-check` Repository.

## Incident Playbook

1. Lage erfassen
- `pwsh ./vo3lkr.ps1 doctor`
- `pwsh ./vo3lkr.ps1 automations-manager:doctor`
- `pwsh ./vo3lkr.ps1 paths`

2. Impact eingrenzen
- `pwsh ./vo3lkr.ps1 verify -Smoke -SkipStatepack`
- Bei Autopilot-Problemen: `pwsh ./vo3lkr.ps1 autopilot -SkipVerify -SkipDaily -Limit 1 -NoDigest`

3. Befunde dokumentieren
- `output/DOCTOR_SUMMARY.json`
- `output/VERIFY_SUMMARY.json` (falls Verify gelaufen)
- `output/AUTOPILOT_SUMMARY.json` (falls Autopilot gelaufen)

## Recovery Playbook

1. Konfiguration/Fundament wiederherstellen
- `pwsh ./vo3lkr.ps1 bootstrap -Overwrite`
- `pwsh ./vo3lkr.ps1 audit`

2. Kernpfad validieren
- `pwsh ./vo3lkr.ps1 verify -CI -SkipStatepack`

3. Betrieb wieder aufnehmen
- `pwsh ./vo3lkr.ps1 automations-manager:resume`
- Optional Sofortlauf: `pwsh ./vo3lkr.ps1 automations-manager:run-now`

## Rollback Playbook

1. Risiko senken (safe mode / stop)
- `pwsh ./vo3lkr.ps1 automations-manager:pause`
- Bei akuter Stoerung: `pwsh ./vo3lkr.ps1 automations-manager:down`

2. Artefakt-/Runtime-Cleanup nur geplant pruefen
- `pwsh ./vo3lkr.ps1 cleanup -Plan`
- Ausfuehrung nur explizit mit `-IUnderstand`

3. Letzten stabilen Zustand pruefen
- `pwsh ./vo3lkr.ps1 verify -Smoke -SkipStatepack`
- Optional: vorhandene `statepack`-Artefakte in `exports/` fuer Restore validieren

## Exit-Kriterien

- `doctor` ohne `fail`
- `verify -Smoke` Exit `0`
- Keine offenen kritischen Guardrail-Verstoesse im letzten Lauf

## Evidence

- `output/DOCTOR_SUMMARY.json`
- `docs/runbooks/INCIDENT_RECOVERY_ROLLBACK_ACCEPTANCE_2026-02-28.md`
