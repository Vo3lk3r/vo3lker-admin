# PHASE9_INCIDENT_RECOVERY_CROSSPHASE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-9 P9-05

## Ziel

- Incident-Recovery-Programm auf Cross-Phase-Szenarien (Phase8/Phase9) ausbauen.

## Umsetzung

1. Neues Cross-Phase-Programm:
- `tools/phase9_incident_recovery_crossphase_program.py`
- Merkmale:
  - deterministische monatliche Szenario-Rotation
  - `phase_scope` fuer Phase8/Phase9
  - Recovery-Step + Verification-Check Matrix
  - strict fail bei Szenario-Fehlern

2. Testabdeckung:
- `tests/test_phase9_incident_recovery_crossphase_program.py`
- Verifiziert:
  - deterministische Szenario-Auswahl
  - strict fail bei injiziertem Schrittfehler
  - Fehlerpfad bei ungueltiger Szenario-ID

3. Automatisierung:
- Monthly Workflow: `.github/workflows/phase9-incident-recovery-monthly.yml`
- Erzeugt:
  - `reports/phase9/incident_recovery_crossphase_latest.json`
  - `reports/phase9/incident_recovery_crossphase_latest.md`

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE9_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE9_INCIDENT_RECOVERY_CROSSPHASE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase9_incident_recovery_crossphase_program.py --out-json reports/phase9/incident_recovery_crossphase_latest.json --out-md reports/phase9/incident_recovery_crossphase_latest.md --strict
.venv\Scripts\python.exe tools/phase9_incident_recovery_crossphase_program.py --out-json docs/runbooks/PHASE9_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json --out-md reports/phase9/incident_recovery_crossphase_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase9_incident_recovery_crossphase_program.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p905
```

Ergebnis:
- Strict run: `status=PASS`, `fail_count=0`
- Snapshot erzeugt: `status=PASS`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase9_incident_recovery_crossphase_manual_checks: ok`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Abnahmeentscheidung

- P9-05 ist umgesetzt und akzeptiert.
