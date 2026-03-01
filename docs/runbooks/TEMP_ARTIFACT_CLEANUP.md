# Temp Artifact Cleanup

## Zweck
Lokales Entfernen von `pytest`/Temp-Verzeichnissen, die `git status` stören oder Permission-Warnungen erzeugen.

## Script
- Path: `tools/cleanup_temp_artifacts.ps1`

## Nutzung
```powershell
# Nur anzeigen
pwsh ./tools/cleanup_temp_artifacts.ps1 -Mode status

# Cleanup ausfuehren
pwsh ./tools/cleanup_temp_artifacts.ps1 -Mode cleanup

# Cleanup + lokale Git-Excludes aktualisieren
pwsh ./tools/cleanup_temp_artifacts.ps1 -Mode cleanup -WriteLocalExclude
```

## Hinweise
- `-WriteLocalExclude` schreibt nur in `.git/info/exclude` (lokal, nicht commitbar).
- Bei ACL-Problemen kann ein erhoehter Run (Admin) notwendig sein.
