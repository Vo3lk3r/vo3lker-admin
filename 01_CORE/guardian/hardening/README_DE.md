# VO3LK3R Windows Hardening: Execution Policy und Signing

Dieses Verzeichnis enthaelt Hardening-Werkzeuge fuer PowerShell im lokalen VO3LK3R-Sandbox-Root:

`C:\Users\volke\Vo3lk3r`

## Dateien

- `hardening_checks.ps1`
  - Prueft Execution Policy (`CurrentUser`, `LocalMachine`)
  - Prueft Admin-Kontext
  - Gibt `PASS` oder `FAIL` aus
  - Zeigt sichere naechste Kommandos (ohne automatische Aenderung)
- `enforce_scope.ps1`
  - Blockiert Ausfuehrung, wenn aktueller Pfad ausserhalb des Sandbox-Roots liegt
  - Schreibt Audit-Eintraege nach:
    - `01_CORE\monitoring\logs\guardian_hardening.log`
- `sign_scripts.ps1` (optional)
  - Kann ein Self-Signed Zertifikat im CurrentUser-Store erstellen
  - Signiert nur Skripte unter:
    - `05_SCRIPTS\`
    - `01_CORE\**\scripts\`
  - Schreibt Signaturbericht ohne Geheimnisse

## Empfohlene Execution Policy fuer VO3LK3R

- Ziel: `RemoteSigned` in Scope `CurrentUser`, falls nicht bereits strenger gesetzt.
- Strengere Policy (`AllSigned`, `Restricted`) bleibt unveraendert.

Beispielkommando (nur manuell ausfuehren):

`Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

## Typischer Ablauf

1. Check ausfuehren:
   - `pwsh -File .\01_CORE\guardian\hardening\hardening_checks.ps1`
2. Scope-Pruefung in Runner-Skripten einbinden:
   - `pwsh -File .\01_CORE\guardian\hardening\enforce_scope.ps1`
3. Optional signieren:
   - `pwsh -File .\01_CORE\guardian\hardening\sign_scripts.ps1`

## Hinweis

`sign_scripts.ps1` ist optional und fragt vor Zertifikatserzeugung explizit nach Bestaetigung.
