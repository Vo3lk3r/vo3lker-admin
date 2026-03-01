# PHASE8_KPI_TARGETS_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-8 P8-02

## Ziel

- Phase-8 KPI-Targets aus Phase-7-Baselines ableiten und als freigegebenen Snapshot versionieren.

## Umsetzung

1. Ableitungs-Tool eingefuehrt:
- `tools/phase8_kpi_target_derivation.py`

2. Testabdeckung:
- `tests/test_phase8_kpi_target_derivation.py`

3. Ergebnis-Snapshots erzeugt:
- `docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.md`

4. Freigabe-Dokument:
- `docs/runbooks/PHASE8_KPI_TARGETS_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase8_kpi_target_derivation.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p802
.venv\Scripts\python.exe tools/phase8_kpi_target_derivation.py --phase7-snapshot docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json --out-json docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.md
```

Ergebnis:
- Teststatus: `1 passed`
- Snapshot: `framework_version=phase8_kpi_v1`, `kpi_count=4`

## Abnahmeentscheidung

- P8-02 ist umgesetzt und akzeptiert.
