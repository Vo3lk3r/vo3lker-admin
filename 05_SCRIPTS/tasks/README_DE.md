# VO3LK3R Task Scheduler Setup

Diese Skripte erzeugen und verwalten geplante Aufgaben fuer VO3LK3R.
Es werden **keine** Aufgaben automatisch registriert, solange Sie `install_tasks.ps1` nicht manuell starten.

## Enthaltene Aufgaben

- `VO3LK3R-Agent-Autokill-Watch`
- `VO3LK3R-Agent-Violation-Watch`
- `VO3LK3R-Incident-Watch`
- `VO3LK3R-Daily-Report`

## Trigger

- Watcher-Aufgaben: jede 1 Minute
- Daily Report: taeglich um 09:00

## Befehle (Copy/Paste)

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\05_SCRIPTS\tasks\install_tasks.ps1
```

Mit optionalen hoechsten Rechten:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\05_SCRIPTS\tasks\install_tasks.ps1 -RunWithHighestPrivileges
```

Aufgaben anzeigen:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\05_SCRIPTS\tasks\list_tasks.ps1
```

VO3LK3R-Aufgaben entfernen (nur Prefix `VO3LK3R-`):

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\05_SCRIPTS\tasks\uninstall_tasks.ps1
```

## Admin vs. Non-Admin

- Ohne Admin funktionieren Aufgaben im Benutzerkontext.
- Mit `-RunWithHighestPrivileges` wird mit hoechster RunLevel-Stufe im aktuellen Benutzerkontext registriert.
- Falls Gruppenrichtlinien das Registrieren blockieren, PowerShell als Administrator starten.

## Logging

Alle Install/Uninstall-Aktionen werden geschrieben nach:

- `01_CORE\monitoring\logs\tasks.log`
