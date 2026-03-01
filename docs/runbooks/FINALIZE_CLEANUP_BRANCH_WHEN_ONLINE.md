# Finalize Cleanup Branch When Online

## Aktueller Stand
- Branch `chore/cleanup-quality-gate-basis` ist lokal **6 Commits ahead** von `origin/main`.
- Push/PR war blockiert durch fehlende Netzwerkverbindung.
- `gh auth status` zeigt: Token ungültig.

## Schrittfolge
```powershell
# 1) GitHub auth reparieren
gh auth login -h github.com
gh auth status

# 2) Branch pushen
git push -u origin chore/cleanup-quality-gate-basis

# 3) PR erstellen (Einzeiler)
pwsh ./scripts/publish_cleanup_pr_when_online.ps1
```

## Optional: PR manuell erstellen
```powershell
gh pr create `
  --base main `
  --head chore/cleanup-quality-gate-basis `
  --title "chore: cleanup baseline with quality-gate/governance foundation" `
  --body-file docs/runbooks/PR_DRAFT_CLEANUP_QUALITY_GATE_BASIS.md
```
