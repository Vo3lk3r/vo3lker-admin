# START HERE (v1.2)

## 1) Tages-Check (empfohlen)
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1
```

Alternative Ein-Befehl-Validierung:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1
```

Optional mit frischem OPS-Snapshot im gleichen Lauf:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1 -IncludeOpsSnapshot
```

Lock uebersteuern (wenn noetig):
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1 -ForceUnlock
```

Erwartung:
- Gesamtstatus `GRUEN`
- Alle **kritischen** Tasks `Found=True` und `LastResult=0`
- Hinweis: `Alert Guard`/`Status Badge` sind Folge-Tasks und nicht Teil der Kernbewertung.

## 2) Sofort alles einmal ausführen
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tasks_once.ps1
```

## 3) Recovery bei Problemen
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_all_tasks.ps1
```

## Wichtige Statusdateien
- `logs/overall_status.txt`
- `logs/task_check_latest.json`
- `logs/verify_latest.md`
- `logs/verify_latest.json`
- `logs/ops_summary_latest.json`
- `logs/alerts_latest.md`
- `logs/ops_health_snapshot_latest.md`
- `logs/status_board_latest.md`
- `logs/scheduler_matrix_latest.md`
- `logs/schedule_vs_runtime_latest.md`

## Badge in der Konsole
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\print_status_badge.ps1
```

## OPS Kurzstatus
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\print_ops_summary.ps1
```

Statuszeile in Datei schreiben:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_ops_status_line.ps1
```

## Doctor-Report
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\doctor_all.ps1
```

## Scheduler-Doctor
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\doctor_scheduler.ps1
```

## Wartung (Logs archivieren)
Dry-Run:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\runbook_maintenance.ps1
```

Anwenden:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\runbook_maintenance.ps1 -Apply
```

## Referenz
- `docs/OPERATIONS_QUICKSTART_DE.md`
- `docs/DIFF_SUMMARY_v1_1_vs_v1_2_DE.md`
- `RELEASE_STATE_DE.md` (wird täglich aktualisiert)

Hinweis: `ops_summary_latest.json` zeigt Verify-Konsistenz (`verify.timestamp_consistent`).

## 12h AutoWork (optional)
Start:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_autowork_12h.ps1
```

Stop:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\stop_autowork_12h.ps1
```
