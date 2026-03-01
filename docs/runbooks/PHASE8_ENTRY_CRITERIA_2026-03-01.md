# PHASE8_ENTRY_CRITERIA_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Owner: Ops + Repo Owner

## Ziel

- Formale Entry-Kriterien fuer den Uebergang von Phase 7 nach Phase 8 definieren.

## Kriterien (YES/NO)

1. `YES/NO` Alle P7-Arbeitspakete (`P7-01` bis `P7-10`) sind mit Acceptance-Evidenz abgeschlossen.
2. `YES/NO` Midterm-Readiness ist nicht `NO_GO` (`GO` oder `GO_WITH_RISKS`).
3. `YES/NO` Risiko-Register hat keine offenen `HIGH`-Risiken.
4. `YES/NO` Decision-Ledger enthaelt den Midterm-Decision-Eintrag (`DEC-2026-03-01-040`).
5. `YES/NO` Weekly-Governance-Automationen fuer P7 laufen reproduzierbar.

## Gate-Regel

- `NO_GO`: mindestens ein blocking Kriterium verletzt.
- `GO_WITH_RISKS`: keine blocking-Verletzung, aber Risiko-Signal verletzt.
- `GO`: alle blocking- und risk-Kriterien bestanden.

## Referenz-Implementierung

- Gate-Tool: `tools/phase7_exit_phase8_entry_gate.py`
- Gate-Test: `tests/test_phase7_exit_phase8_entry_gate.py`
- Weekly-Workflow: `.github/workflows/phase7-exit-phase8-entry-gate-weekly.yml`
