# PHASE7_EXIT_PHASE8_ENTRY_GATE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-7 P7-10

## Ziel

- Phase-7 Exit und Phase-8 Entry als reproduzierbares, evidenzbasiertes Gate formalisieren.

## Umsetzung

1. Gate-Tool eingefuehrt:
- `tools/phase7_exit_phase8_entry_gate.py`
- Prueft:
  - Vorhandensein aller P7-Acceptance-Evidenzen (`P7-01` bis `P7-09`)
  - Vorhandensein von `PHASE8_ENTRY_CRITERIA_2026-03-01.md`
  - Midterm-Decision im Decision-Ledger (`DEC-2026-03-01-040`)
  - Keine offenen `HIGH`-Risiken im Phase-7 Risiko-Register
  - Midterm-Decision ist nicht `NO_GO`

2. Testabdeckung:
- `tests/test_phase7_exit_phase8_entry_gate.py`
- Verifiziert:
  - `GO` bei erfuellten Blocking-Kriterien
  - `NO_GO` bei offenem `HIGH`-Risiko (`--strict` Exit 10)

3. Automation:
- `.github/workflows/phase7-exit-phase8-entry-gate-weekly.yml`
- Erzeugt:
  - `reports/phase7/phase8_entry_gate_latest.json`
  - `reports/phase7/phase8_entry_gate_latest.md`

4. Governance-Dokumente:
- `docs/runbooks/PHASE8_ENTRY_CRITERIA_2026-03-01.md`
- `docs/runbooks/PHASE7_EXIT_PHASE8_ENTRY_GATE_2026-03-01.md`
- `docs/runbooks/PHASE8_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_ENTRY_GATE_SNAPSHOT_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase7_exit_phase8_entry_gate.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p710_run
.venv\Scripts\python.exe tools/phase7_exit_phase8_entry_gate.py --repo-root . --required-decision-id DEC-2026-03-01-040 --risk-register docs/runbooks/PHASE7_RISK_REGISTER_2026-03-01.md --midterm-review-json docs/runbooks/PHASE7_MIDTERM_READINESS_REVIEW_2026-03-01.json --out-json reports/phase7/phase8_entry_gate_latest.json --out-md reports/phase7/phase8_entry_gate_latest.md --strict
.venv\Scripts\python.exe tools/phase7_exit_phase8_entry_gate.py --repo-root . --required-decision-id DEC-2026-03-01-040 --risk-register docs/runbooks/PHASE7_RISK_REGISTER_2026-03-01.md --midterm-review-json docs/runbooks/PHASE7_MIDTERM_READINESS_REVIEW_2026-03-01.json --out-json docs/runbooks/PHASE8_ENTRY_GATE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE8_ENTRY_GATE_SNAPSHOT_2026-03-01.md
```

Ergebnis:
- Gate-Entscheidung: `GO`
- Blocking Fails: `0`
- Risk Fails: `0`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase7_exit_phase8_entry_gate_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Abnahmeentscheidung

- P7-10 ist umgesetzt und akzeptiert.
