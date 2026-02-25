# Release Notes: Secrets Audit & Vault Migration Toolkit (2026-02-25)

## Zweck
Windows-first Toolkit zur lokalen Secret-Erkennung, sicheren Bereinigung und kontinuierlichen Kontrolle ohne Klartext-Leaks.

## Enthaltene Komponenten
- `tools/security/secrets_audit/patterns.json`
- `tools/security/secrets_audit/scan_secrets.ps1`
- `tools/security/secrets_audit/test_secrets.py`
- `tools/security/secrets_audit/precommit_staged_scan.ps1`
- `tools/security/secrets_audit/install_precommit_hook.ps1`
- `tools/security/secrets_audit/uninstall_precommit_hook.ps1`
- `tools/security/secrets_audit/secrets_audit_daily.ps1`
- `tools/security/secrets_audit/install_daily_task.ps1`
- `tools/security/secrets_audit/uninstall_daily_task.ps1`
- `tools/security/secrets_audit/run_daily_now.ps1`
- `tools/security/secrets_audit/status.ps1`
- `tools/security/secrets_audit/reports/.gitkeep`

## Sicherheitsprinzipien
- Keine Secret-Klartexte in Reports.
- Reports enthalten nur `masked` + `sha256`.
- Safe Defaults aktiv: Excludes, Dateigrößenlimit, Textdatei-Fokus.
- Git-Hygiene erweitert über `.gitignore`.

## Verifikation (Session)
- Direkter Git-Hook (`.git/hooks/pre-commit`) erfolgreich installiert.
- Staged-Secret-Test erkannt und blockiert (Exit-Code `10`).
- Daily-Status verfügbar (`Daily Scan Pass: True`, `Daily Live Pass: True`).

## Betriebsnotiz
- In eingeschränkten Umgebungen können Schreibzugriffe auf `.git/hooks` oder Git-Index erhöhte Rechte benötigen.
