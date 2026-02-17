# VO3LK3R DOC SYNC ENGINE (v1)
Datum: 2026-02-15

Ziel:
- Sections (Abschnitte) in Markdown-Dateien **stabil** einfügen/aktualisieren
- ohne PowerShell-Quote-Probleme
- mit Backup + Diff-Preview + Idempotenz
- optional Autostart / Scheduled Run

Kernidee:
- Jede Section liegt als eigene Datei unter `sections/`
- `doc_sync_engine.py` patcht Ziel-Dokumente anhand von Markern:
  <!-- VO3LK3R:BEGIN <ID> --> ... <!-- VO3LK3R:END <ID> -->

Quickstart:
1) Entpacken in dein Repo z.B. `FINAL_CORE/DOC_SYNC/`
2) `python doc_sync_engine.py --apply`
3) Prüfen: `git diff`

Not-Aus:
- Wenn `AUTOPILOT_OFF` im Repo-Root existiert, wird NICHT geschrieben.
