# VO3LK3R Release Pack Builder

Dieses Modul erstellt ein reproduzierbares Release-Paket als ZIP unter `04_OUTPUT\releases`.

## Inhalt des Release-Packs

- Ausgewaehlte Module laut `release_config.json`
- `manifest.json` (Version, Zeitstempel, Include-Liste, Git-Commit, Environment-Zusammenfassung)
- `evidence_excerpt.json` mit:
  - letzte 200 Zeilen aus `guardian.log`
  - sanitisierte `violations.json`
  - letzte Audit-Eintraege
- `sha256_manifest.json` mit Hashes aller aufgenommenen Dateien

## Sicherheit

- Schutzpfade und Secrets werden nicht aufgenommen.
- Dateien wie `.env`, `id_rsa`, `*.pem`, `.git` sowie `01_SYSTEM\SECRETS` werden geblockt.

## Aufruf

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\05_SCRIPTS\vo3lkr_release_pack.ps1
```

## Logging

Builder-Events werden geschrieben nach:

- `01_CORE\monitoring\logs\release_pack.log`
