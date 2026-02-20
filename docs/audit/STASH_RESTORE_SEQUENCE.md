# STASH_RESTORE_SEQUENCE

Stand: 2026-02-20 17:14

## Ziel
Kontrollierte, verlustfreie Rueckfuehrung der aktuellen meta-codex-* Stashes.

## Empfohlene Reihenfolge
1. meta-codex-config-drift-sovereign-mesh (klein, gezielt)
2. meta-codex-untracked-root-cleanup (nur Root-Artefakte)
3. meta-codex-untracked-broken-links-plan (einzelne Plan-Datei)
4. meta-codex-phase7-linkfix-artifacts (Phase7-Snapshots/Linkfix)
5. meta-codex-post-skill-foreign-changes (groesster Sammelstash)

## Sicheres Vorgehen je Stash
`powershell
# 1) Branch fuer Review
 git switch -c review/stash-temp

# 2) Stash anwenden (ohne drop)
 git stash apply stash@{N}

# 3) Nur gewuenschte Dateien uebernehmen
 git add <ausgewaehlte_dateien>
 git commit -m "review: selective restore from stash@{N}"

# 4) Zurueck auf Arbeitsbranch und cherry-pick
 git switch feat/phase-8.1-8.2-evaluator-governance
 git cherry-pick <commit_sha>

# 5) Erst danach optional stash droppen
 git stash drop stash@{N}
`

## Stop-Regeln
- Bei Secret-/Credential-Dateien sofort abbrechen.
- Kein git reset --hard, kein git clean -fd, kein force push.
- Bei Konflikten: nicht loesen erzwingen, stattdessen selektiv neu anwenden.

## Stash-Details (Statistik)
=== stash@{0} :: meta-codex-post-skill-foreign-changes ===
 AGENTS.md                       |  5 ++-
 docs/evidence/EVIDENCE_INDEX.md |  7 ++--
 docs/evidence/manifest.json     | 83 +++++++++++++++++++++++++++++++++++++++--
 docs/metrics/benchmarks.yml     |  9 +++--
 4 files changed, 92 insertions(+), 12 deletions(-)

=== stash@{1} :: meta-codex-phase7-linkfix-artifacts ===
 docs/phase7_8/DOCUMENTATION_INDEX.md | 162 +++++++++++++++++------------------
 1 file changed, 81 insertions(+), 81 deletions(-)

=== stash@{2} :: meta-codex-untracked-broken-links-plan ===

=== stash@{3} :: meta-codex-config-drift-sovereign-mesh ===
 config/sovereign_mesh.json | 216 ++++++++++++++++++++++++++++++++++++++++++++-
 1 file changed, 212 insertions(+), 4 deletions(-)

=== stash@{4} :: meta-codex-untracked-root-cleanup ===
