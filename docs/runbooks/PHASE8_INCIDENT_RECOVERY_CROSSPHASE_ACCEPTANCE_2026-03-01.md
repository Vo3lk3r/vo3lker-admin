# PHASE8_INCIDENT_RECOVERY_CROSSPHASE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-8 P8-05

## Ziel

- Incident-Recovery-Programm auf Cross-Phase-Szenarien ausbauen.

## Umsetzung

1. Neues Cross-Phase-Programm:
- `tools/phase8_incident_recovery_crossphase_program.py`
- Merkmale:
  - deterministische monatliche Szenario-Rotation
  - `phase_scope` fuer Phase7/Phase8
  - Recovery-Step + Verification-Check Matrix
  - strict fail bei Szenario-Fehlern

2. Testabdeckung:
- `tests/test_phase8_incident_recovery_crossphase_program.py`
- Verifiziert:
  - deterministische Szenario-Auswahl
  - strict fail bei injiziertem Schrittfehler
  - Fehlerpfad bei ungueltiger Szenario-ID

3. Automatisierung:
- Monthly Workflow: `.github/workflows/phase8-incident-recovery-monthly.yml`
- Erzeugt:
  - `reports/phase8/incident_recovery_crossphase_latest.json`
  - `reports/phase8/incident_recovery_crossphase_latest.md`

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE8_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_INCIDENT_RECOVERY_CROSSPHASE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase8_incident_recovery_crossphase_program.py --out-json reports/phase8/incident_recovery_crossphase_latest.json --out-md reports/phase8/incident_recovery_crossphase_latest.md --strict
.venv\Scripts\python.exe tools/phase8_incident_recovery_crossphase_program.py --out-json docs/runbooks/PHASE8_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json --out-md reports/phase8/incident_recovery_crossphase_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase8_incident_recovery_crossphase_program.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p805
```

Ergebnis:
- Strict run: `status=PASS`, `fail_count=0`
- Snapshot erzeugt: `status=PASS`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase8_incident_recovery_crossphase_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Abnahmeentscheidung

- P8-05 ist umgesetzt und akzeptiert.
