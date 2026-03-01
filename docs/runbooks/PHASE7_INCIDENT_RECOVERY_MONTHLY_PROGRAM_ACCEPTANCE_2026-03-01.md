# PHASE7_INCIDENT_RECOVERY_MONTHLY_PROGRAM_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-7 P7-05

## Ziel

- Szenariobasiertes Monatsprogramm fuer Incident-Recovery-Drills mit reproduzierbarer Automation und Governance-Evidenz bereitstellen.

## Umsetzung

1. Neues Programm-Tool:
- `tools/phase7_incident_recovery_monthly_program.py`
- Enthalten:
  - Szenario-Katalog (`SCN-DATA-CORRUPTION`, `SCN-DEPENDENCY-OUTAGE`, `SCN-PERF-REGRESSION`)
  - monatliche deterministische Szenario-Rotation
  - optionales Fix-Szenario (`--scenario-id`)
  - strict-fail Gate (`--strict`)
  - Failure-Injection (`--inject-failure`)

2. Testabdeckung:
- `tests/test_phase7_incident_recovery_monthly_program.py`
- Verifiziert:
  - deterministische Szenarioauswahl
  - strict-fail bei injiziertem Recovery-Step-Fehler
  - Exit `2` bei ungueltiger Szenario-ID

3. Automatisierung:
- Monthly Workflow: `.github/workflows/phase7-incident-recovery-monthly.yml`
- Erzeugt `reports/phase7/incident_recovery_monthly_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE7_INCIDENT_RECOVERY_MONTHLY_PROGRAM_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_INCIDENT_RECOVERY_MONTHLY_PROGRAM_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase7_incident_recovery_monthly_program.py --today 2026-03-01 --out-json reports/phase7/incident_recovery_monthly_latest.json --out-md reports/phase7/incident_recovery_monthly_latest.md --strict
.venv\Scripts\python.exe tools/phase7_incident_recovery_monthly_program.py --today 2026-03-01 --out-json docs/runbooks/PHASE7_INCIDENT_RECOVERY_MONTHLY_PROGRAM_SNAPSHOT_2026-03-01.json --out-md reports/phase7/incident_recovery_monthly_latest.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase7_incident_recovery_monthly_program.py --basetemp tmp_pytest_p705_local
```

Ergebnis:
- Strict run: `status=PASS`, `scenario_id=SCN-PERF-REGRESSION`, `fail_count=0`
- Snapshot erzeugt: `status=PASS`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase7_incident_recovery_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Evidenz

- `tools/phase7_incident_recovery_monthly_program.py`
- `tests/test_phase7_incident_recovery_monthly_program.py`
- `.github/workflows/phase7-incident-recovery-monthly.yml`
- `reports/phase7/incident_recovery_monthly_latest.json`
- `reports/phase7/incident_recovery_monthly_latest.md`
- `docs/runbooks/PHASE7_INCIDENT_RECOVERY_MONTHLY_PROGRAM_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_INCIDENT_RECOVERY_MONTHLY_PROGRAM_2026-03-01.md`

## Abnahmeentscheidung

- P7-05 ist umgesetzt und akzeptiert.
