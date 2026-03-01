# Drift-Quarantaene (lokal, sicher)

Stand: 2026-02-23 01:24:17
Branch: fix/gitguardian-clean-squash
HEAD: 024429de

## Ausgefuehrte Bloecke
- Block B: docs/** + ops/** (Secret-Filter aktiv)
- Block D: tools/** + scripts/** + .github/workflows/** (Secret-Filter aktiv)
- Block C: src/** + tests/** + eval/** + dashboard/** (Secret-Filter aktiv)
- Block A: Root/Legacy (Retry mit gequoteten Pfaden ausgeschlossen)

## Stash-Liste (neueste zuerst)
stash@{0}: On fix/gitguardian-clean-squash: drift-quarantine: block-a root-legacy retry 2026-02-23_01-23-49
stash@{1}: On fix/gitguardian-clean-squash: drift-quarantine: block-a root-legacy 2026-02-23_01-23-15
stash@{2}: On fix/gitguardian-clean-squash: drift-quarantine: block-c src-tests-eval-dashboard 2026-02-23_01-22-13
stash@{3}: On fix/gitguardian-clean-squash: drift-quarantine: block-d tools-scripts-workflows 2026-02-23_01-21-29
stash@{4}: On fix/gitguardian-clean-squash: drift-quarantine: block-b docs-ops 2026-02-23_01-20-45
stash@{5}: On feat/phase-8.1-8.2-evaluator-governance: wip/drift-before-clean-branch-2026-02-22

## Rest-Drift nach Quarantaene
- Offene Aenderungen: 41
- Rest ist ueberwiegend secret-relevant oder absichtlich ausgeschlossen (.env, token/key/secret-bezogene Pfade, gequotete Sonderpfade).

## Restore (gezielt)
- Letzten Block wiederherstellen: `git stash apply stash@{0}`
- Vorletzten Block wiederherstellen: `git stash apply stash@{1}`
- Einzelne Stashes nach Pruefung entfernen: `git stash drop stash@{n}`

## Safety
- Kein reset, kein clean, kein force push, keine Historie-Umschreibung.
- Secret-Filter aktiv: .env/key/token/credential/password/vault/secret-Dateien nicht gestasht.
