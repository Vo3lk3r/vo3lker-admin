# Task Workflow

Standardisierte Task-Ausführung mit Ticket + Review-Report.

## Neuer Task

```powershell
pwsh ./tools/new_task_folder.ps1 -Title "Mein Task" -Root .
```

Erzeugt:
- `docs/tasks/<date>__<slug>/TASK_TICKET.md`
- `docs/tasks/<date>__<slug>/REVIEW_REPORT.md`

## Templates

- `docs/tasks/templates/TASK_TICKET_TEMPLATE_DE.md`
- `docs/tasks/templates/REVIEW_REPORT_TEMPLATE_DE.md`
- `docs/tasks/templates/CODEX_TASK_PROMPT_SKELETON_EN.md`
- `docs/tasks/templates/PLANS_MD_SKELETON_EN.md`
- `docs/tasks/templates/AGENTS_MD_SNIPPET_EN.md`

## Minimalprozess

1. Ticket vor Start ausfüllen (Ziel, Scope, DoD, Gates).
2. Umsetzung durchführen.
3. Review-Report ausfüllen (Was/Warum/Tests/Risiken/Rollback/Next).
