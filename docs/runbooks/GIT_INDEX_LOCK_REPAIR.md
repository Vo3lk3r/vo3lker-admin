# Git Index Lock Repair (Windows)

## Symptom
`fatal: Unable to create '.git/index.lock': Permission denied`

## Ziel
Lokale Git-Operationen (`add`, `commit`, `checkout`) wiederherstellen, ohne Historie zu verändern.

## Schrittfolge
```powershell
# 1) stale lock entfernen
Remove-Item -Force ".git\index.lock" -ErrorAction SilentlyContinue

# 2) testen, ob Git wieder schreibt
git status --porcelain
```

Wenn weiter blockiert:
```powershell
# 3) PowerShell als Admin, dann gezielter Retry
Remove-Item -Force ".git\index.lock" -ErrorAction SilentlyContinue
git add -A
```

## Guardrails
- Kein `git reset --hard`
- Kein `git clean -fdx`
- Keine Branch-Rewrites
