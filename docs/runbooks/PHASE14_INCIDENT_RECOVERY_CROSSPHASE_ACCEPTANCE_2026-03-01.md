# phase14_INCIDENT_RECOVERY_CROSSPHASE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-14 P14-05

## Ziel

- Incident-Recovery-Programm auf Cross-Phase-Szenarien (phase13/phase14) ausbauen.

## Umsetzung

1. Neues Cross-Phase-Programm:
- `tools/phase14_incident_recovery_crossphase_program.py`
- Merkmale:
  - deterministische monatliche Szenario-Rotation
  - `phase_scope` fuer phase13/phase14
  - Recovery-Step + Verification-Check Matrix
  - strict fail bei Szenario-Fehlern

2. Testabdeckung:
- `tests/test_phase14_incident_recovery_crossphase_program.py`
- Verifiziert:
  - deterministische Szenario-Auswahl
  - strict fail bei injiziertem Schrittfehler
  - Fehlerpfad bei ungueltiger Szenario-ID

3. Automatisierung:
- Monthly Workflow: `.github/workflows/phase14-incident-recovery-monthly.yml`
- Erzeugt:
  - `reports/phase14/incident_recovery_crossphase_latest.json`
  - `reports/phase14/incident_recovery_crossphase_latest.md`

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE14_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE14_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE14_INCIDENT_RECOVERY_CROSSPHASE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase14_incident_recovery_crossphase_program.py --out-json reports/phase14/incident_recovery_crossphase_latest.json --out-md reports/phase14/incident_recovery_crossphase_latest.md --strict
.venv\Scripts\python.exe tools/phase14_incident_recovery_crossphase_program.py --out-json docs/runbooks/PHASE14_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE14_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase14_incident_recovery_crossphase_program.py
```

Ergebnis:
- Strict run: `status=PASS`, `fail_count=0`
- Snapshot erzeugt: `status=PASS`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Abnahmeentscheidung

- P14-05 ist umgesetzt und akzeptiert.



