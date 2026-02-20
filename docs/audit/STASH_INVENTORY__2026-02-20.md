# STASH INVENTAR

Datum: 2026-02-20
Branch: feat/phase-8.1-8.2-evaluator-governance

## Überblick
- Gesamt geprüft: 10 Stashes
- Arbeitsbaum aktuell: clean
- Ziel: kontrollierte Bereinigung ohne Datenverlust

## Klassifizierung

1. `stash@{0}` `meta-codex-drift-artifacts-only`
- Umfang: groß (24 Dateien, inkl. config/docs/src/tools)
- Risiko: HOCH
- Empfehlung: behalten bis inhaltlich einzeln geprüft

2. `stash@{1}` `workspace-drift-guard-20260220-192656`
- Umfang: 1 Datei, `input/thumb_topic_001.md` gelöscht
- Risiko: NIEDRIG
- Empfehlung: löschbar, wenn Datei nicht mehr benötigt

3. `stash@{2}` `workspace-drift-guard-20260220-192555`
- Umfang: 9 untracked Markdown-Dateien (Roadmap/Reports)
- Risiko: MITTEL
- Empfehlung: optional in `docs/archive/` übernehmen oder danach löschen

4. `stash@{3}` `meta-codex-post-skill-foreign-changes`
- Umfang: 4 Dateien, inkl. `docs/evidence/manifest.json`
- Risiko: MITTEL
- Empfehlung: behalten bis klar ist, ob Inhalte bereits integriert

5. `stash@{4}` `meta-codex-phase7-linkfix-artifacts`
- Umfang: 1 Datei, `docs/phase7_8/DOCUMENTATION_INDEX.md` reflow
- Risiko: NIEDRIG
- Empfehlung: i.d.R. löschbar

6. `stash@{5}` `meta-codex-untracked-broken-links-plan`
- Umfang: 1 untracked Datei `BROKEN_LINKS_FIX_PLAN.md`
- Risiko: NIEDRIG
- Empfehlung: in `docs/archive/` übernehmen oder löschen

7. `stash@{6}` `meta-codex-config-drift-sovereign-mesh`
- Umfang: `config/sovereign_mesh.json` substantiell
- Risiko: HOCH
- Empfehlung: behalten, nur gezielt auf Nebenbranch prüfen

8. `stash@{7}` `meta-codex-untracked-root-cleanup`
- Umfang: 9 untracked Root-Reports (`SYSTEM_MAP.md`, `ACTION_TODAY.md`, ...)
- Risiko: NIEDRIG
- Empfehlung: löschbar (Inhalte wurden bereits neu erzeugt)

9. `stash@{8}` `gitguardian-targeted-unblock-v2`
- Umfang: kleine produktive Änderungen (pyproject/registers/src/version/tests)
- Risiko: HOCH
- Empfehlung: behalten bis gesondert validiert

10. `stash@{9}` `gitguardian-foreign-changes-temp`
- Umfang: 13 Dateien, inkl. config/src/docs/registers
- Risiko: HOCH
- Empfehlung: behalten, nur isoliert auf Nebenbranch prüfen

## Empfohlene Sofort-Bereinigung (niedriges Risiko)
- Kandidaten: `stash@{1}`, `stash@{4}`, `stash@{5}`, `stash@{7}`
- Vorgehen: erst optional Sicherung in `docs/archive/`, danach `git stash drop`

## Nächste Schritte
1. Niedrigrisiko-Stashes gezielt löschen.
2. Mittel/Hoch-Risiko-Stashes nur auf separatem Branch einzeln anwenden.
3. Nach jeder Bereinigung `guardian.py plan` ausführen.
