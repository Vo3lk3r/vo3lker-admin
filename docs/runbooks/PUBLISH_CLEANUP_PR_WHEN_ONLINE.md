# Publish Cleanup PR (When Online)

## Zweck
Sobald GitHub erreichbar ist, Branch pushen und PR automatisch erstellen.

## Voraussetzungen
- Branch: `chore/cleanup-quality-gate-basis`
- `gh auth login` bereits erfolgt

## Ausführung
```powershell
pwsh ./scripts/publish_cleanup_pr_when_online.ps1
```

## Vollautomatisch (Preflight + Publish)
```powershell
pwsh ./scripts/finalize_cleanup_publish.ps1
```

## Optional
```powershell
pwsh ./scripts/publish_cleanup_pr_when_online.ps1 `
  -Branch "chore/cleanup-quality-gate-basis" `
  -Base "main"
```
