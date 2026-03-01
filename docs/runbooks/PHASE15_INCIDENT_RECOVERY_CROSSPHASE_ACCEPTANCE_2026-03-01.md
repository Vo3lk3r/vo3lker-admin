# phase15_INCIDENT_RECOVERY_CROSSPHASE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-15 P15-05

## Ziel

- Incident-Recovery-Programm auf Cross-Phase-Szenarien (phase14/phase15) ausbauen.

## Umsetzung

1. Neues Cross-Phase-Programm:
- `tools/phase15_incident_recovery_crossphase_program.py`
- Merkmale:
  - deterministische monatliche Szenario-Rotation
  - `phase_scope` fuer phase14/phase15
  - Recovery-Step + Verification-Check Matrix
  - strict fail bei Szenario-Fehlern

2. Testabdeckung:
- `tests/test_phase15_incident_recovery_crossphase_program.py`
- Verifiziert:
  - deterministische Szenario-Auswahl
  - strict fail bei injiziertem Schrittfehler
  - Fehlerpfad bei ungueltiger Szenario-ID

3. Automatisierung:
- Monthly Workflow: `.github/workflows/phase15-incident-recovery-monthly.yml`
- Erzeugt:
  - `reports/phase15/incident_recovery_crossphase_latest.json`
  - `reports/phase15/incident_recovery_crossphase_latest.md`

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE15_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE15_INCIDENT_RECOVERY_CROSSPHASE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase15_incident_recovery_crossphase_program.py --out-json reports/phase15/incident_recovery_crossphase_latest.json --out-md reports/phase15/incident_recovery_crossphase_latest.md --strict
.venv\Scripts\python.exe tools/phase15_incident_recovery_crossphase_program.py --out-json docs/runbooks/PHASE15_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE15_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase15_incident_recovery_crossphase_program.py
```

Ergebnis:
- Strict run: `status=PASS`, `fail_count=0`
- Snapshot erzeugt: `status=PASS`
- Teststatus: `3 passed`

## Abnahmeentscheidung

- P15-05 ist umgesetzt und akzeptiert.
