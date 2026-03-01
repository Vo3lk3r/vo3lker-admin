# Secrets Triage (2026-02-25)

## Kurzstatus
- Scanner-Fundlage reduziert (Test-Fixture bereinigt).
- Offene kritische Funde sind lokal in Alt-Artefakten:
- `backups/snapshot_20260128_024300/.env`
- `output/AUTOPILOT_START.log`

## Befund-Cluster (nur masked + sha256)
1. `GitHub Token`  
   - masked: `ghp_…1vBK`  
   - sha256: `03b958625b2220e63408b9a7eebfb3839fce766ccb1f91d2d76f69866abf043c`  
   - Fundort: `backups/snapshot_20260128_024300/.env`

2. `Telegram Bot Token` (gleicher Fingerprint in 2 Dateien)  
   - masked: `8575…Trsw`  
   - sha256: `5171f35f6d73c0cb5a75c06ad9e69d166d60c23291514fb9cd4f7872371d2666`  
   - Fundorte:
   - `backups/snapshot_20260128_024300/.env`
   - `output/AUTOPILOT_START.log`

## Priorität (wichtig)
1. **Sofort rotieren/revoken**:
- GitHub Token
- Telegram Bot Token

2. **Lokale Alt-Artefakte bereinigen**:
- `backups/snapshot_20260128_024300/.env` entfernen/verschlüsseln
- `output/AUTOPILOT_START.log` ersetzen oder löschen

3. **Danach erneut scannen**:
```powershell
pwsh ./tools/security/secrets_audit/scan_secrets.ps1 -Roots "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
```

## Sicherer Betrieb
- Keine Klartext-Secrets in Reports.
- Nur masked + sha256.
- `.gitignore` bleibt strikt für `.env`, `.kdbx`, `vault/`, Report-JSON.
