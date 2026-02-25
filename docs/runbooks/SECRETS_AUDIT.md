# Secrets Audit & Vault Migration (Windows, einfach)

## Ziel
Dieses Runbook hilft dir, Secret-Leaks lokal zu finden und sicher zu beheben.
Wichtig: Nie Secret-Werte in Reports, Chat oder Git speichern.

## Was wird genutzt
- Scanner: `tools/security/secrets_audit/scan_secrets.ps1`
- Live-Status-Test: `tools/security/secrets_audit/test_secrets.py`
- Regeln: `tools/security/secrets_audit/patterns.json`
- Reports: `tools/security/secrets_audit/reports/`

## Regel 1: Rotation/Revocation zuerst
Wenn ein Secret gefunden wird:
1. Secret sofort im Anbieter sperren/rotieren.
2. Neues Secret erzeugen.
3. Altes Secret als kompromittiert behandeln.
4. Erst dann Code/Dateien bereinigen.

## Regel 2: Wo Secrets speichern
- Nutze KeePassXC (`secrets.kdbx`) als Hauptspeicher.
- Nutze `.env` nur lokal und nur wenn wirklich nötig.
- Nie Secrets in Git, Markdown, Tickets oder Logs ablegen.

## Schritt-für-Schritt (sehr einfach)
1. PowerShell im Repo öffnen.
2. Scan starten:
```powershell
pwsh ./tools/security/secrets_audit/scan_secrets.ps1
```
3. Report prüfen:
- Datei endet auf `__secrets_findings.json` und `__secrets_status.json`.
- Nur `masked` + `sha256` sind enthalten, keine Klartexte.
4. Bei Findings:
- Secret rotieren/revoken.
- Datei bereinigen.
- Erneut scannen, bis Status `pass`.

## Live-Status-Test (API erreichbar?)
Der Test prüft nur, ob gesetzte Env-Secrets funktionieren.
Getestet werden nur vorhandene Env-Keys:
- `OPENAI_API_KEY`
- `GITHUB_TOKEN`
- `TELEGRAM_BOT_TOKEN`

Start:
```powershell
python ./tools/security/secrets_audit/test_secrets.py
```

Hinweis:
- In restriktiven Netzwerken kann `URLError` normal sein.
- Auch dann werden keine Secret-Werte ausgegeben.

## Optional: einfacher pre-commit Scan (gestagte Dateien)
Script:
- `tools/security/secrets_audit/precommit_staged_scan.ps1`

Manuell ausführen:
```powershell
pwsh ./tools/security/secrets_audit/precommit_staged_scan.ps1
```

Wenn Treffer gefunden werden, blockiert das Script den Commit mit Exit-Code `10`.

Hook installieren (automatisch bei `git commit`):
```powershell
pwsh ./tools/security/secrets_audit/install_precommit_hook.ps1
```

Hook entfernen:
```powershell
pwsh ./tools/security/secrets_audit/uninstall_precommit_hook.ps1
```

Hinweis für eingeschränkte Umgebungen:
- Die Hook-Installation nutzt einen direkten Git-Hook (`.git/hooks/pre-commit`) ohne Python-`pre-commit`-Cache.
- Dadurch funktioniert der Schutz auch dann, wenn globale Cache-Pfade nicht beschreibbar sind.

## Daily Automation (Windows Task Scheduler)
Daily Runner:
- `tools/security/secrets_audit/secrets_audit_daily.ps1`

Manuell:
```powershell
pwsh ./tools/security/secrets_audit/secrets_audit_daily.ps1
pwsh ./tools/security/secrets_audit/secrets_audit_daily.ps1 -SkipLive
```

Task installieren:
```powershell
pwsh ./tools/security/secrets_audit/install_daily_task.ps1 -StartTime "19:00" -Root "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
```

Hinweis:
- `-SkipLive` ist sinnvoll in Umgebungen ohne Internetzugang.

Task sofort lokal ausführen:
```powershell
pwsh ./tools/security/secrets_audit/run_daily_now.ps1 -Root "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check" -SkipLive
```

Task entfernen:
```powershell
pwsh ./tools/security/secrets_audit/uninstall_daily_task.ps1
```

Status anzeigen:
```powershell
pwsh ./tools/security/secrets_audit/status.ps1
```

## DoD Checkliste
- [ ] `.gitignore` schützt `*.env`, `.env.*`, `*.kdbx`, `vault/`, Report-JSONs.
- [ ] Scan läuft ohne Fehler.
- [ ] Reports enthalten nur `masked` + `sha256`.
- [ ] Kein Secret-Klartext in Git (`git diff --cached` geprüft).
- [ ] Gefundene Secrets wurden zuerst rotiert/revoked.
- [ ] Live-Test-Report geschrieben (oder bewusst wegen Netzwerk übersprungen).

## Ops-Abschlussblock (3 Befehle)
```powershell
pwsh ./tools/security/secrets_audit/status.ps1
pwsh ./tools/security/secrets_audit/run_daily_now.ps1 -Root "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check" -SkipLive
pwsh ./tools/security/secrets_audit/precommit_staged_scan.ps1
```
