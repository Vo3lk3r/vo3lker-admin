# Repo Guardian

`tools/repo_guardian/repo_guardian.ps1` prueft lokale Git-Risiken ohne Netzwerkzugriff.

## Modi

- `-Mode preflight`: Gesamtzustand des Workspace + staged Risiken.
- `-Mode staged`: Nur staged-bezogene Risiken.

## Ausfuehrung

```powershell
pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode preflight
pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode staged
```

## Gepruefte Punkte

- Git-Status-Zusammenfassung (staged/unstaged/untracked).
- Secret-Muster in `git diff --cached` (keine Secret-Werte im Output).
- Blockierte sensible Dateitypen in staged Files (`.env*`, `*.pem`, `id_rsa`, Token-Dumps, `key_inventory`).
- Warnung fuer neu hinzugefuegte staged Dateien groesser als 25 MB.

## Reports

Ausgaben landen in `tools/repo_guardian/out/`:

- `repo_guardian_preflight_latest.txt`
- `repo_guardian_preflight_latest.json`
- `repo_guardian_staged_latest.txt`
- `repo_guardian_staged_latest.json`

## Exit-Codes

- `0` = OK
- `1` = nur Warnungen
- `2` = blockiert (hohes Risiko)
