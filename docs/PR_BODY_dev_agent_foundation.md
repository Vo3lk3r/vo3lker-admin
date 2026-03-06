# PR: Dev-Agent Foundation

## Problem

Der Workspace hatte keine einheitliche Foundation fuer einen selbstaufbauenden Dev-Agent-Lauf mit klaren Root-Startpunkten, Verifikation, Commit-Vorbereitung und taeglicher Routine.

## Aenderung

- Root-Starter und ein zentrales PowerShell-Kontrollmenue hinzugefuegt
- Dev-Agent-Skripte fuer Bootstrap, Status, Verify, Daily, Commit-Plan, Stage-Plan und Release-Prep hinzugefuegt
- System-Map-Erzeugung gehaertet und echte Output-Dateien abgesichert
- Dokumentation und Status-Schema fuer die neue Dev-Agent-Schicht hinzugefuegt
- Generierte Registry-, Status- und Verify-Artefakte aktualisiert

## Validierung

- `pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode preflight`
- `pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\self_test.ps1`
- `.\run_dev_agent.ps1`
- `.\run_control_menu.ps1 -Shortcut a -Json`
- `.\run_control_menu.ps1 -Shortcut r -Json`

## Risiko und Rollback

- Hauptrest-Risiko ist nur ein `warn`, wenn ein Healthcheck bei nicht sauberem Git-Workspace laeuft
- Rollback ist einfach ueber Ruecknahme der drei lokalen Commits auf diesem Branch moeglich
