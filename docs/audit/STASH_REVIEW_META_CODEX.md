# STASH_REVIEW_META_CODEX

Stand: 2026-02-20
Branch: feat/phase-8.1-8.2-evaluator-governance

## Ziel
Kontrollierte, verlustfreie Aufloesung der offenen Stashes.

## Relevante Stashes (Prioritaet)

1) stash@{0} - gitguardian-targeted-unblock-v2
- Umfang: 4 Dateien, kleine lokale Differenzen.
- Betroffene Dateien:
  - pyproject.toml
  - registers/audit_log.csv
  - src/version.py
  - tests/integration/test_smoke_cli.py
- Empfehlung: als erstes pruefen; selektiv anwenden, falls noch relevant.

2) stash@{1} - gitguardian-foreign-changes-temp
- Umfang: 13 Dateien, mittlere Reichweite.
- Schwerpunkt: AGENTS/Manifest/Benchmark/Autonomous-Tooling.
- Empfehlung: nur nach Datei-fuer-Datei-Pruefung anwenden.

3) stash@{2} - gitguardian-autopilot-hide-patches
- Umfang: sehr gross; viele Patch-Dateien + fruehe GitGuardian-Artefakte.
- Risiko: kann aktuellen Stand stark verwirren.
- Empfehlung: nicht direkt anwenden; zuerst in separatem Branch inspizieren.

4) stash@{3} - gitguardian-autopilot-cleanup
- Umfang: sehr gross (historischer Voll-Workspace-Stand).
- Risiko: sehr hoch fuer Drift/Regression.
- Empfehlung: nur fuer Forensik/Recovery behalten, nicht produktiv anwenden.

## Sichere Aufloesungsstrategie
1. Backup-Tag setzen (optional): `git tag backup-before-stash-review-2026-02-20`
2. Fuer jeden Stash separaten Temp-Branch nutzen:
   - `git switch -c review/stash-0`
   - `git stash apply stash@{0}`
   - nur gewuenschte Dateien uebernehmen, dann zurueck auf Hauptbranch
3. Nach erfolgreicher Uebernahme einzelnen Stash droppen.
4. Grosse historische Stashes (2/3) nur nach Bedarf anfassen.

## Entscheidungsvorschlag
- Jetzt aktiv bearbeiten: stash@{0}
- Vorlaeufig behalten: stash@{1}
- Archiviert behalten: stash@{2}, stash@{3}
