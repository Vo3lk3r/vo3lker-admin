# PR: Dev-Agent Foundation

## Problem

Der Workspace hatte keine einheitliche Foundation fuer einen selbstaufbauenden Dev-Agent-Lauf mit klaren Root-Startpunkten, Verifikation, Commit-Vorbereitung und taeglicher Routine.

## Aenderung

- Root-Starter und ein zentrales PowerShell-Kontrollmenue hinzugefuegt
- Dev-Agent-Skripte fuer Bootstrap, Status, Verify, Daily, Commit-Plan, Stage-Plan und Release-Prep hinzugefuegt
- Recovery-, Push-Plan-, Manifest- und Probe-Skripte fuer den Dev-Agent hinzugefuegt
- System-Map-Erzeugung gehaertet und echte Output-Dateien abgesichert
- Dokumentation, Status-Schema, Push-Plan und PR-Notizen fuer die neue Dev-Agent-Schicht hinzugefuegt
- Control-Center-Manifest als zentrale Foundation-Datei eingefuehrt
- Monitoring- und Control-Center-API/UI um Manifest-, Recovery-, Verify- und Probe-Daten erweitert
- Generierte Registry-, Status- und Verify-Artefakte aktualisiert
- Root-Starter fuer Secret-Env-Laden und Key-Health hinzugefuegt
- Monitoring-UI um klickbare `Keys`- und `Healthcheck`-Statuschips erweitert
- Control-Center-API um Key-Health- und aktuellen Healthcheck-Report erweitert
- Report-Center um direkte `Manifest`, `Probe`, `Verify`, `Recovery`, `Healthcheck` und `Keys`-Zugaenge erweitert
- Dashboard um `RUN HISTORY` mit Dev-Agent-Laufhistorie erweitert
- Root-Refresh fuer das Control Center hinzugefuegt
- Timeline-Filter, Limit und lesbarere Probe-Details fuer Operator-UX ergaenzt
- `.cmd`-Starter fuer den Control-Center-Refresh hinzugefuegt
- Timeline jetzt mit Sortierung und optionaler Gruppierung nach Status
- Report-Center jetzt mit `content`-/`paths`-Modus
- UX-Refresh-Wrapper fuer Control-Center plus Menue-Refresh hinzugefuegt
- Timeline jetzt auch mit Suche und Datumsfiltern fuer letzte Laeufe
- Report-Center zeigt jetzt einen kompakten Statusblock fuer die letzten Reports
- Eigener `.cmd`-Starter fuer den UX-Refresh hinzugefuegt
- Dashboard zeigt jetzt auch einen Runtime-Statusblock fuer PID, Port und Listener-Zustand
- Neue Root-Diagnose fuer das Control Center plus Menue-Eintrag und Dashboard-Action
- Key-Health nutzt bei Secret-Zugriffsproblemen jetzt einen sicheren Latest-Report-Fallback
- Neuer Stabilize-Runner kombiniert `ensure`, `diagnose`, `refresh` und `ux-refresh`
- Dashboard zeigt jetzt `health_summary` und markiert Key-Health als `live` oder `cached_report`

## Validierung

- `pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode preflight`
- `pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\self_test.ps1`
- `.\run_dev_agent.ps1`
- `.\run_dev_agent_recover.ps1 -ForceFull`
- `.\run_control_menu.ps1 -Shortcut a -Json`
- `.\run_control_menu.ps1 -Shortcut r -Json`
- `.\run_control_center_http_probe.ps1`

## Risiko und Rollback

- Hauptrest-Risiko liegt jetzt im lokalen Control-Center-Runtime-Kontext; einzelne Probes koennen ausserhalb des Recovery-Laufs in dieser Shell weiter `warn` zeigen
- Rollback ist ueber Ruecknahme der Branch-Commits auf `chore/dev-agent-foundation` moeglich
