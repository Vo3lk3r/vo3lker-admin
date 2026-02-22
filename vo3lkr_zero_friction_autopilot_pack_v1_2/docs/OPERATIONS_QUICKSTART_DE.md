# OPERATIONS QUICKSTART (v1.2)
_Stand: 2026-02-20_

## Ziel
Schnelle Betriebsanleitung für den täglichen lokalen Betrieb des ZeroFriction-Packs v1.2.

## Aktive Tasks
- `VO3LK3R ZeroFriction Status v1.2`
- `VO3LK3R ZeroFriction Snapshot v1.2`
- `VO3LK3R ZeroFriction Health Summary v1.2`
- `VO3LK3R ZeroFriction OPS Snapshot v1.2`
- `VO3LK3R ZeroFriction Alert Guard v1.2`
- `VO3LK3R ZeroFriction Status Badge v1.2`
- `VO3LK3R ZeroFriction Release State v1.2`
- `VO3LK3R ZeroFriction Doctor v1.2`
- `VO3LK3R ZeroFriction Verify-All v1.2`
- `VO3LK3R ZeroFriction Status Board v1.2`
- `VO3LK3R ZeroFriction OPS Status Line v1.2`

## Bewertungslogik
- `overall_status` wird aus **kritischen Tasks** berechnet:
  - Status, Snapshot, Health Summary, OPS Snapshot
- `Alert Guard` und `Status Badge` sind **nicht-kritische Folge-Tasks**.
- Deshalb kann `overall_status=GRUEN` sein, auch wenn die beiden Folge-Tasks historisch noch `LastResult=1` zeigen.

## 1) Schnell-Check (60 Sekunden)
Empfohlen (ein Befehl):
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1
```

OPS-Kurzzeile:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\print_ops_summary.ps1
```

OPS-Kurzzeile in Datei:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_ops_status_line.ps1
```

Kompakter Vollcheck:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1
```

Optional mit frischem OPS-Snapshot im selben Lauf:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1 -IncludeOpsSnapshot
```

JSON-Export (für Logs/Monitoring):
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1 -AsJson -JsonOutFile .\logs\task_check_latest.json
```
Hinweis: Der Task `VO3LK3R ZeroFriction OPS Snapshot v1.2` aktualisiert diese JSON-Datei automatisch bei jedem Lauf.

Oder einzeln:
```powershell
schtasks /Query /TN "VO3LK3R ZeroFriction Status v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Snapshot v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Health Summary v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction OPS Snapshot v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Alert Guard v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Status Badge v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Release State v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Doctor v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Verify-All v1.2" /V /FO LIST
schtasks /Query /TN "VO3LK3R ZeroFriction Status Board v1.2" /V /FO LIST
```

Sollzustand:
- `Status: Bereit`
- `Letztes Ergebnis: 0`

## 2) Manuell sofort ausführen
```powershell
schtasks /Run /TN "VO3LK3R ZeroFriction Status v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Snapshot v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Health Summary v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction OPS Snapshot v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Alert Guard v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Status Badge v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Release State v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Doctor v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Verify-All v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Status Board v1.2"
```

Danach 3-5 Sekunden warten und erneut `... /Query ...` ausführen.

## 3) Wichtige Ausgabedateien
- `logs/status_latest.txt`
- `logs/health_summary_latest.md`
- `logs/ops_health_snapshot_latest.md`
- `logs/overall_status.txt` (nur `GRUEN|GELB|ROT`)
- `logs/scheduler_doctor_latest.md`
- `logs/verify_latest.md`
- `logs/verify_latest.json`
- `logs/ops_summary_latest.json`
- `logs/ops_status_line.txt`
- `logs/alerts_latest.md`
- `logs/status_badge_latest.txt`
- `logs/status_board_latest.md`
- `logs/snapshots/` (Snapshot-Ordner)

## 4) Typische Fehlerbilder
- `Letztes Ergebnis: 1` bei Status:
  - meist fehlendes Tool `tools/one_line_status.py`
  - oder Python-Pfad nicht verfügbar
- `Letztes Ergebnis: 2` bei Snapshot:
  - meist fehlendes Tool `tools/make_snapshot.py`
  - oder ein Eingabepfad fehlt
- `Task nicht gefunden oder nicht abfragbar` im Health-Report:
  - kommt vor, wenn `schtasks` lokal nicht sauber antwortet
  - Report wird trotzdem geschrieben (degradierter Modus)
- `Scheduler nicht verfuegbar` im Task-Check:
  - deutet auf lokales Scheduler-/Berechtigungsproblem hin
  - erst Scheduler-Zugriff reparieren, dann Tasks neu pruefen/installieren
  - Sammel-Skripte brechen in diesem Fall jetzt sofort mit klarer Meldung ab
- `verify_all` bricht mit Lock ab (ExitCode `2`):
  - ein anderer Verify-Lauf ist noch aktiv (`logs/verify_all.lock`)
  - warten oder mit `-ForceUnlock` starten
  - optionales Lock-Alter: `-LockMaxMinutes <n>`

## 5) Recovery
Neuinstallation der Tasks:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_status_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_snapshot_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_health_summary_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_ops_health_snapshot_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_alert_guard_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_status_badge_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_release_state_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_doctor_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_verify_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\install_status_board_task.ps1
```
Oder als Sammelbefehl:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_all_tasks.ps1
```

Neuaufbau prüfen:
```powershell
schtasks /Run /TN "VO3LK3R ZeroFriction Status v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Snapshot v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Health Summary v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction OPS Snapshot v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Alert Guard v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Status Badge v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Release State v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Doctor v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Verify-All v1.2"
schtasks /Run /TN "VO3LK3R ZeroFriction Status Board v1.2"
```

## 6) Sauber stoppen (optional)
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_status_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_snapshot_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_health_summary_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_ops_health_snapshot_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_alert_guard_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_status_badge_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_release_state_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_doctor_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_verify_task.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_status_board_task.ps1
```
Oder als Sammelbefehl:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\uninstall_all_tasks.ps1
```

## 7) Alle Tasks einmal ausführen
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tasks_once.ps1
```

## 8) Lokale Wartung (Log-Archive)
Dry-Run (empfohlen):
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\runbook_maintenance.ps1
```

Anwenden:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\runbook_maintenance.ps1 -Apply
```

Verhalten:
- Alte Dateien in `logs/` (aelter als 14 Tage) werden nach `logs/archive/YYYY-MM/` verschoben.
- Es werden keine Dateien geloescht.

## 9) Doctor-Refresh
- `doctor_all.ps1` aktualisiert standardmaessig zuerst:
  - `logs/task_check_latest.json`
  - `logs/overall_status.txt`
- Optional ohne Refresh:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\doctor_all.ps1 -SkipRefreshTaskCheck
```

## 10) Scheduler-Doctor
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\doctor_scheduler.ps1
```

Ausgabe:
- `logs/scheduler_doctor_latest.md`
- `logs/scheduler_matrix_latest.md` und `logs/schedule_vs_runtime_latest.md` zeigen bei Scheduler-Ausfall jetzt den Grund im Reportkopf.
- `logs/ops_summary_latest.json` enthaelt Verify-Konsistenzfelder:
  - `verify.timestamp_consistent`
  - `verify.timestamp_delta_seconds`

## Nächste Schritte
1. Täglich kurz `health_summary_latest.md` prüfen.
2. Bei Fehlercode ungleich `0` zuerst manuell starten, dann Tools/Pfade prüfen.
