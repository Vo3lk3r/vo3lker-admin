# Flaky Weekly Automation - Acceptance

Datum: 2026-02-28  
Owner: Ops / CI Governance  
Scope: P4-04 (`Flaky-Report automatisieren (woechentlich) und Trends versionieren`)

## Ziel

- Woechentliche automatische Berechnung der Flaky-Rate fuer `ci.yml`.
- Versionierte Trendhistorie im Repo zur Governance-Nachvollziehbarkeit.

## Umsetzung

- Neuer Workflow: `.github/workflows/flaky-weekly.yml`
  - Trigger: `schedule` (Montag 03:10 UTC) + `workflow_dispatch`
  - Erzeugt datierte Reports:
    - `reports/phase4/flaky_ci_report_YYYY-MM-DD.json`
    - `reports/phase4/flaky_ci_report_YYYY-MM-DD.md`
  - Pflegt Trend-Datei:
    - `reports/phase4/flaky_ci_trend.jsonl`
  - Laedt Artefakte hoch und committed Report-Aenderungen auf `main`.

- Tool erweitert: `tools/phase4_flaky_ci_report.py`
  - Neuer Parameter `--trend-file`
  - Append/Replace je `week_start_utc` (keine Duplikate pro Woche)
  - Chronologische Sortierung der Trend-Eintraege.

## Verifikation

1. Unit-Tests fuer Trend-Logik:
   - `tests/test_phase4_flaky_ci_report.py`
2. Workflow statisch vorhanden und validierbar:
   - `.github/workflows/flaky-weekly.yml`
3. Report-Dateien und Trend-Datei unter `reports/phase4/`.

## Abnahme

- Ergebnis: `PASS`
- P4-04 Status: `umgesetzt`
