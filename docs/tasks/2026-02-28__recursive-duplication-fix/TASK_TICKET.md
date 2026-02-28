# TASK TICKET

Ziel:
Rekursive Repo-Duplizierung bei Report-/Statepack-Prozessen dauerhaft verhindern und den Schutz als prüfbaren Guard im Workflow verankern.

Scope:
- In Scope: Analyse vorhandener Duplikationspfade, Guard-Konzept, Implementierung eines Pfadschutzes in Packaging/Cleanup-Pfaden, Regression-Test.
- Out of Scope: Genereller Umbau der gesamten Autopilot-Architektur.

DoD:
- [x] Ticket für reales Technik-Task angelegt und spezifiziert.
- [x] Ist-Zustand gescannt (keine aktuelle `reports/.../bundle` Rekursion gefunden).
- [x] Guard gegen Self-Nesting in `tools/make_repo_root_zip.ps1` (oder aufrufender Stelle) implementiert.
- [x] Mindestens ein Test für Guard-Logik ergänzt.
- [x] `vo3lkr.ps1 verify` läuft ohne neue Pfadartefakte.

Priorität:
P1

Deadline:
2026-03-03 18:00 (Europe/Berlin)

Risiko:
Medium

Gates:
- Keine destruktiven Löschaktionen ohne explizite Freigabe.
- Keine Secrets in Logs/Reports.
- Änderungen nur unter RepoRoot.
- Smoke/Regression-Tests vor Abschluss.

Inputs:
- `COMPREHENSIVE_ANALYSIS_REPORT.md` (Hinweis auf historisches `reports/.../bundle` Problem)
- `tools/make_repo_root_zip.ps1`
- `vo3lkr.ps1` (statepack/casepack Aufrufer)

Outputs:
- `docs/tasks/2026-02-28__recursive-duplication-fix/TASK_TICKET.md`
- `docs/tasks/2026-02-28__recursive-duplication-fix/REVIEW_REPORT.md`
- `tools/make_repo_root_zip.ps1` (OutDir Guardrails)
- `tests/test_make_repo_root_zip_guard.py`
