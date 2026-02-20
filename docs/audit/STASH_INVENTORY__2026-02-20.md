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

## Update 2026-02-20 21:51 (Re-Triage nach Bereinigung)

### Verbleibende Stashes
- `stash@{0}` meta-codex-drift-artifacts-only -> HOCH
- `stash@{1}` workspace-drift-guard-20260220-192555 -> MITTEL (nur untracked Plan-/Report-Dateien)
- `stash@{2}` meta-codex-post-skill-foreign-changes -> MITTEL
- `stash@{3}` meta-codex-config-drift-sovereign-mesh -> HOCH
- `stash@{4}` gitguardian-targeted-unblock-v2 -> HOCH
- `stash@{5}` gitguardian-foreign-changes-temp -> HOCH
- `stash@{6}` gitguardian-autopilot-hide-patches -> MITTEL/HOCH (große Patch-Löschungen)
- `stash@{7}` gitguardian-autopilot-cleanup -> HOCH
- `stash@{8}` WIP feat/meta-governor-workflow -> HOCH (fremder Feature-Kontext)
- `stash@{9}` WIP feat/phase-8.3-8.4-history-dashboard -> HOCH (fremder Branch-Kontext)
- `stash@{10}` On feat/phase4-wk1-coverage -> HOCH
- `stash@{11}` WIP feat/phase4-wk1-coverage -> HOCH

### Entscheidung
- Keine weitere automatische Löschung ohne isolierten Nebenbranch-Review.
- Priorität bleibt: stabiler Hauptbetrieb + saubere Autopilot-Gates.

### Nächste Schritte
1. Optional je HOCH-Risiko-Stash: `git stash branch <tmp-branch> stash@{n}` und gezielte Prüfung.
2. Erst nach erfolgreichem Testlauf gezielt übernehmen oder löschen.
3. Hauptbranch weiter clean halten.

## Update 2026-02-20 22:00 (weitere Bereinigung)
- Zusätzlich entfernt:
  - `meta-codex-post-skill-foreign-changes`
  - `meta-codex-config-drift-sovereign-mesh` (veraltet gegenüber aktuellem Ledger-Stand in `config/sovereign_mesh.json`)
  - `gitguardian-targeted-unblock-v2` (überholter Unblock-Zwischenstand)
  - `gitguardian-autopilot-hide-patches` (nicht gewünschte Patch-Löschspur)
- Verbleibende Stashes: 10
- Hauptbranch weiterhin clean, Guardian-Plan weiterhin `ok`.
