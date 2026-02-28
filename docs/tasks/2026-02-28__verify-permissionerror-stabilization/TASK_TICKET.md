# TASK TICKET

Ziel:
`vo3lkr.ps1 verify` wieder auf einen stabilen Green-Run bringen, mit Fokus auf die aktuellen PermissionError-Fehlerketten in Step 4 (Testlauf).

Scope:
- In Scope: Reproduzierbare Analyse der PermissionError-Ursachen, gezielte Fixes in Tests/Test-Harness/Pfadhandling, Verify-Smoke bis grün.
- Out of Scope: Breite Feature-Entwicklung außerhalb der Verify-Stabilisierung.

DoD:
- [x] Folgeticket aus realem Verify-Run angelegt.
- [x] Hauptursache(n) der PermissionError-Kette identifiziert und dokumentiert.
- [x] Mindestens ein reproduzierender und ein absichernder Test ergänzt/angepasst.
- [x] `pytest`-Teilmenge (betroffene Bereiche) grün.
- [x] `pwsh ./vo3lkr.ps1 verify` erneut ausgeführt und erfolgreich.

Priorität:
P0

Deadline:
2026-03-02 18:00 (Europe/Berlin)

Risiko:
High

Gates:
- Keine destruktiven Aktionen ohne explizite Freigabe.
- Keine Secrets in Logs/Reports.
- Fixes minimal-invasiv und testgestützt.
- Verify-Endlauf als Abnahme-Gate.

Inputs:
- `output/VERIFY_SUMMARY.json` (Run vom 2026-02-28, Status `fail`)
- Fehlerbild aus `pwsh ./vo3lkr.ps1 verify` (Step 4: viele PermissionError + Folgeschäden)
- `tests/run.py`, betroffene Testdateien unter `tests/`

Outputs:
- `docs/tasks/2026-02-28__verify-permissionerror-stabilization/TASK_TICKET.md`
- `docs/tasks/2026-02-28__verify-permissionerror-stabilization/REVIEW_REPORT.md`
- Zielgerichtete Code-/Testanpassungen zur Verify-Stabilisierung
