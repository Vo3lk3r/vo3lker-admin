# TASK TICKET

Ziel:
Den neuen Task-Workflow projektweit nutzbar machen (Template-Nutzung standardisieren, Einstieg dokumentieren, Team-Start vereinheitlichen).

Scope:
- In Scope: Task-Ordnerstruktur verwenden, Ticket/Report je Task pflegen, README-Workflow nutzen.
- Out of Scope: Änderung an produktiver Agentenlogik, CI-Gates oder Sicherheitsrichtlinien.

DoD:
- [x] Neuer Task-Ordner für Rollout angelegt.
- [x] Ticket mit klaren Gates/Outputs formuliert.
- [ ] Bei nächstem Arbeitspaket Ticket vor Start ausfüllen.
- [ ] Nach Umsetzung Review-Report vollständig abschließen.

Priorität:
P1

Deadline:
2026-03-02 12:00 (Europe/Berlin)

Risiko:
Low

Gates:
- Keine Secrets in Ticket/Report.
- Nur erlaubte Repo-Pfade.
- Mindestnachweis: Script-Run oder Dateiprüfung als Smoke.
- Rollback vorab definiert.

Inputs:
- `docs/tasks/templates/*`
- `tools/new_task_folder.ps1`
- `README.md` Abschnitt "Task Workflow (Templates)"

Outputs:
- `docs/tasks/2026-02-28__task-workflow-rollout/TASK_TICKET.md`
- `docs/tasks/2026-02-28__task-workflow-rollout/REVIEW_REPORT.md`
