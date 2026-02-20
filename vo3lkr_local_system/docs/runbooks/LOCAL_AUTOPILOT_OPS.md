# LOCAL AUTOPILOT OPS

## Zweck
Kurzleitfaden für den lokalen Betrieb des VO3LK3R Autopilot-Systems unter Windows.

## Kernbefehle
1. Health anzeigen:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File vo3lkr_local_system/scripts/run_autopilot.ps1 -ShowHealthOnly
```
2. One-Cycle ausführen:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File vo3lkr_local_system/scripts/run_autopilot.ps1 -Once -SleepSeconds 1
```
3. Dauerlauf:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File vo3lkr_local_system/scripts/run_autopilot.ps1
```

## Exitcodes (run_autopilot.ps1)
- `0`: Gesund, keine manuellen Gates offen.
- `10`: Scheduler-Fehler (Joblauf fehlgeschlagen).
- `20`: `repo_health_last.json` fehlt.
- `30`: Lauf ok, aber manueller Prüfbedarf.

## Geplante Aufgaben
- Zyklischer Autopilot:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File vo3lkr_local_system/scripts/install_autopilot_task.ps1
```
- Täglicher Health-Report:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File vo3lkr_local_system/scripts/install_health_report_task.ps1
```

## Wichtige Artefakte
- Repo Health: `vo3lkr_local_system/logs/audit/repo_health_last.json`
- Observability: `vo3lkr_local_system/logs/metrics/observability_snapshot.json`
- Error Summary: `vo3lkr_local_system/logs/errors/error_summary.json`
- Manual Gate Queue: `vo3lkr_local_system/out/_MANUAL_REVIEW/`

## Störungshandling (Kurz)
1. Health prüfen (`-ShowHealthOnly`).
2. One-Cycle manuell starten.
3. Bei Exitcode `30`: `_MANUAL_REVIEW` prüfen/freigeben.
4. Bei Exitcode `10`/`20`: Logs prüfen und `repo_health` erneut ausführen.

## Nächste Schritte
1. Täglichen Health-Task installieren.
2. Bei Bedarf Incident-Template aus `logs/errors/INCIDENT_NOTE_TEMPLATE.md` ausfüllen.
