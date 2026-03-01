# RISK_GATES (DE)

## Low Risk (autonom ok)
- Read-only Checks (git status, list files, parse logs)
- Report/Markdown/PDF erzeugen
- Zusammenfassen/Komprimieren

## Medium Risk (Gate)
- Änderungen in Repo-Dateien
- CI/Workflows anpassen
- Auto-Commits

→ Nur mit: Diff + DoD + Rollback-Plan

## High Risk (STOP)
- Upload/Publish (YouTube live, öffentlich)
- Deletes/Format/Registry/Systempfade
- Irgendwas mit Secrets/Credentials

→ STOP + explizite Freigabe
