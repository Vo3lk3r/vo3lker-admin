# VO3LK3R — 30 Tage Execution (Woche 1)

Ziel der Woche: Klarheit + Momentum mit einem einzigen Primary Track.
Primary Track: GitGuardian/Drift-Guard Stabilisierung.

## Tag 1
- Fokus: Workspace-Drift stabilisieren.
- Deliverable: `scripts/drift_guard_run_once.ps1` Dry-Run + Reallauf dokumentiert.
- Done:
  - `docs/audit/DRIFT_GUARD_SHORT_REPORT.md` vorhanden.
  - `docs/audit/DRIFT_GUARD_DETAIL_LOG.md` vorhanden.
  - `docs/audit/DRIFT_GUARD_RISK.md` vorhanden.

## Tag 2
- Fokus: Autopilot-Sicherheitsgates prüfen.
- Deliverable: `guardian.py plan`, `guardian.py scan`, `guardian.py run-once` einmal durchlaufen.
- Done:
  - Tagesstatus unter `logs/gitguardian_autopilot/status/` aktualisiert.
  - Blocker klar benannt (falls vorhanden).

## Tag 3
- Fokus: Blocker reduzieren (nur lokale sichere Maßnahmen).
- Deliverable: gezielter Drift-Artefakt-Stash (kein globales Stash).
- Done:
  - `git stash list` zeigt benannten Drift-Stash.
  - Keine Secret-Dateien automatisch bearbeitet.

## Tag 4
- Fokus: Check-Qualität sichern.
- Deliverable: lokale Verifikation ausführen.
- Done:
  - `python -m compileall tools/gitguardian_autopilot -q` erfolgreich.
  - `python -m pytest -q tests/tools/test_gitguardian_autopilot_*.py` erfolgreich.

## Tag 5
- Fokus: Run-once Robustheit.
- Deliverable: Lock/Panic/Commit-Fehler-Pfade einmal gezielt testen.
- Done:
  - Lock-Konflikt führt zu sauberem Abbruch.
  - Panic-Datei stoppt Schreibaktionen.
  - Commit-Fehler entstaget staged Dateien.

## Tag 6
- Fokus: Betriebsklarheit.
- Deliverable: kurzer Operativ-Status (2-3 Absätze).
- Done:
  - Aktuelle Stashes dokumentiert.
  - Offene lokale Änderungen dokumentiert.
  - Nächste 3 Maßnahmen festgelegt.

## Tag 7
- Fokus: Wochen-Review.
- Deliverable: Review-Protokoll (fertig/stoppen/vereinfachen).
- Done:
  - Was wurde fertig?
  - Was wird gestoppt?
  - Was wird vereinfacht?

## Tagesroutine (jeden Tag)
1. 5 Minuten Fokusfrage: Was ist heute sichtbar fertig?
2. 90 bis 180 Minuten Deep Work ohne Kontextwechsel.
3. 10 Minuten Ergebnis sichern (Report/Commit/Doku).
4. 5 Minuten Kurzreview (was lief gut, was blockiert).

## Stop-Regeln
- Kein neues Tool ohne zwingenden Grund.
- Kein Scope-Sprung in Nebenprojekte.
- Keine Perfektionierung ohne klaren Nutzen.

## Nächste Schritte
1. Heute Tag 1 oder Tag 2 aktiv abhaken.
2. Am Tagesende nur ein sichtbares Ergebnis sichern.
