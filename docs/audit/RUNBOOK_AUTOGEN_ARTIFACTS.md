# RUNBOOK_AUTOGEN_ARTIFACTS

Stand: 2026-02-20
Scope: Lokale Betriebsstabilitaet fuer Vo3lk3r + GitGuardian Autopilot

## Ziel
Automatisch erzeugte lokale Artefakte duerfen den sicheren Autopilot-Lauf nicht blockieren.

## Beobachtete Artefaktklassen

1) Root-Notizdateien (sporadisch)
- Beispiele:
  - ACTION_TODAY.md
  - SYSTEM_MAP.md
  - DIFF_SUMMARY.md
  - NEXT_10_TASKS.md
  - REPO_SCAN_REPORT.md
  - SYSTEM_MAP_DIFF.md
  - SYSTEM_MAP_PATCH_PREVIEW.md
  - EXECUTION_LOG.md
  - POST_EXECUTE_VALIDATION.md
  - BROKEN_LINKS_FIX_PLAN.md
- Risiko: ausserhalb Allowlist -> Autopilot blockiert korrekt.

2) Phase7-Snapshot/Backup-Dateien
- Beispiele:
  - docs/phase7_8/DOCUMENTATION_INDEX.md.bak_*
  - docs/phase7_8/*.snapshot_*
  - BATCH_*_LINK_FIX_RESULT.md
- Risiko: untracked/outside allowlist -> Autopilot blockiert korrekt.

3) Drift auf Konfig/Runtime-Dateien
- Beispiel:
  - config/sovereign_mesh.json
- Risiko: unerwartete Aenderung; muss bewusst bewertet werden.

## Aktive lokale Schutzmassnahmen (nicht gepusht)
Datei: .git/info/exclude

Eingetragene Muster:
- ACTION_TODAY.md
- SYSTEM_MAP.md
- docs/phase7_8/*.bak_*
- BATCH_*_LINK_FIX_RESULT.md
- docs/phase7_8/*.snapshot_*

Hinweis: Diese Regeln sind lokal und veraendern keine Repo-Policy.

## Stash-Strategie (verlustfrei)
Bei unerwarteten Artefakten:
1. Zustand pruefen: `git status --short`
2. Gezielt sichern: `git stash push -u -m "<zweck>" -- <pfad1> <pfad2>`
3. Healthcheck: `powershell -File tools/gitguardian_autopilot/ps/gitguardian.ps1 -Command run-once`
4. Erst nach Bewertung wieder anwenden.

## Troubleshooting

A) run-once blockiert mit "Dateien ausserhalb Allowlist"
- Ursache: meist neue untracked Root-Dateien oder Snapshots.
- Aktion: gezielt stashen oder lokal excluden.

B) Commit fehlschlaegt wegen pre-commit Hook
- Ursache: Hook modifiziert Datei (z. B. EOF fixer).
- Aktion: Datei normalisieren, dann run-once erneut starten.

C) LastTaskResult != 0 beim Scheduled Task
- `Get-ScheduledTaskInfo -TaskName "Vo3lk3r GitGuardian Autopilot"`
- Report/Audit lesen:
  - logs/gitguardian_autopilot/reports/
  - logs/gitguardian_autopilot/audit.log

## Betriebsempfehlung
- Regelbetrieb: Scheduled Task + run-once.
- Bei Stoerung: zuerst Artefakt-Drift isolieren, dann erneut pruefen.
- Keine globalen Ignore-Regeln ohne bewusste Teamentscheidung.
