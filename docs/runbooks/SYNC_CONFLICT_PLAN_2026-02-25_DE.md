# Sync Conflict Plan (2026-02-25)

## Ausgangslage
Branch: `fix/gitguardian-clean-squash`  
Ziel: Sync mit `origin/main` ohne Verlust lokaler Arbeit.

Preview-Ergebnis:
- `origin/main` ahead by `7`
- Branch ahead by `76`
- Konflikte beim Merge-Preview in genau diesen Dateien:
  - `tests/tools/test_gitguardian_autopilot_smoke.py`
  - `tools/gitguardian_autopilot/README.md`
  - `tools/gitguardian_autopilot/config.example.yml`
  - `tools/gitguardian_autopilot/config.yml`
  - `tools/gitguardian_autopilot/guardian.py`
  - `tools/gitguardian_autopilot/ps/install_schtask.ps1`
  - `tools/gitguardian_autopilot/ps/uninstall_schtask.ps1`

## Empfohlene Resolve-Strategie
Für diese 7 Konfliktdateien Version aus `origin/main` übernehmen (`theirs` beim Merge),
um bereits gemergte Mainline-Änderungen zu priorisieren und Drift zu reduzieren.

## Sichere Schrittfolge (lokal)
```powershell
# 0) Aktuellen Zustand sichern (inkl. untracked)
git stash push -u -m "sync-pre-main-2026-02-25"

# 1) Main aktualisieren und Merge starten
git fetch origin
git merge --no-ff origin/main

# 2) Bei Konflikten: für die 7 bekannten Dateien MAIN-Version nehmen
git checkout --theirs tests/tools/test_gitguardian_autopilot_smoke.py
git checkout --theirs tools/gitguardian_autopilot/README.md
git checkout --theirs tools/gitguardian_autopilot/config.example.yml
git checkout --theirs tools/gitguardian_autopilot/config.yml
git checkout --theirs tools/gitguardian_autopilot/guardian.py
git checkout --theirs tools/gitguardian_autopilot/ps/install_schtask.ps1
git checkout --theirs tools/gitguardian_autopilot/ps/uninstall_schtask.ps1

# 3) Auflösen abschließen
git add tests/tools/test_gitguardian_autopilot_smoke.py
git add tools/gitguardian_autopilot/README.md
git add tools/gitguardian_autopilot/config.example.yml
git add tools/gitguardian_autopilot/config.yml
git add tools/gitguardian_autopilot/guardian.py
git add tools/gitguardian_autopilot/ps/install_schtask.ps1
git add tools/gitguardian_autopilot/ps/uninstall_schtask.ps1
git commit -m "merge: sync fix/gitguardian-clean-squash with origin/main (resolve gitguardian add/add conflicts)"

# 4) Gesicherten Arbeitsstand zurückholen und manuell prüfen
git stash pop
```

## Validierung nach Merge
```powershell
git status -sb
pwsh ./tools/security/secrets_audit/status.ps1
pwsh ./tools/security/secrets_audit/precommit_staged_scan.ps1
```

## Abbruch (falls nötig)
```powershell
git merge --abort
```
