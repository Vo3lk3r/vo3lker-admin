# TASK TICKET

Ziel:
Task-Template-Pack in den regulären Repo-Workflow übernehmen und einen sofort nutzbaren Startpunkt für neue Aufgaben bereitstellen.

Scope:
- In Scope: Entpacken, Ablage in `docs/tasks/templates`, Helper-Script in `tools/new_task_folder.ps1`, Erzeugung eines ersten Task-Ordners.
- Out of Scope: Änderungen an Orchestrator-Logik, CI-Pipeline, Evaluator-Code.

DoD:
- [x] Templates liegen versionierbar in `docs/tasks/templates`.
- [x] `tools/new_task_folder.ps1` ist im Repo vorhanden und ausführbar.
- [x] Ein konkreter Task-Ordner unter `docs/tasks/` ist erstellt.
- [ ] Optional: Verlinkung der Templates in `README.md` ergänzen.

Priorität:
P1

Deadline:
2026-03-01 18:00 (Europe/Berlin)

Risiko:
Low

Gates:
- Secrets: Keine Secrets/Token-Werte in Tickets oder Reports.
- Allowlist: Nur Dateien innerhalb des Repos ändern.
- Tests: Für diesen Docs/Scaffold-Task kein Runtime-Test nötig; Script-Run als Smoke.
- Rollback: Entfernen von `docs/tasks/templates/*`, `tools/new_task_folder.ps1`, `docs/tasks/2026-02-28__arbeitsmodell-setup/*`.

Inputs:
- `Downloads_von_ChatGPT/VO3LK3R_TASK_TEMPLATE_PACK_2026-02-28.zip`

Outputs:
- `docs/tasks/templates/README_DE.md`
- `docs/tasks/templates/TASK_TICKET_TEMPLATE_DE.md`
- `docs/tasks/templates/CODEX_TASK_PROMPT_SKELETON_EN.md`
- `docs/tasks/templates/AGENTS_MD_SNIPPET_EN.md`
- `docs/tasks/templates/PLANS_MD_SKELETON_EN.md`
- `docs/tasks/templates/REVIEW_REPORT_TEMPLATE_DE.md`
- `tools/new_task_folder.ps1`
- `docs/tasks/2026-02-28__arbeitsmodell-setup/TASK_TICKET.md`
- `docs/tasks/2026-02-28__arbeitsmodell-setup/REVIEW_REPORT.md`
