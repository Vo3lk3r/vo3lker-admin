# DAILY SCHEDULE (v1.2)

## Ziel
Schneller Überblick über die geplanten täglichen Laufzeiten aller ZeroFriction-Tasks.

## Laufplan
1. `VO3LK3R ZeroFriction Status v1.2`
   Intervall: alle 30 Minuten
2. `VO3LK3R ZeroFriction Snapshot v1.2`
   Zeit: 08:10 täglich
3. `VO3LK3R ZeroFriction Health Summary v1.2`
   Zeit: 08:20 täglich
4. `VO3LK3R ZeroFriction OPS Snapshot v1.2`
   Zeit: 08:30 täglich
5. `VO3LK3R ZeroFriction Alert Guard v1.2`
   Zeit: 08:40 täglich
6. `VO3LK3R ZeroFriction Status Badge v1.2`
   Zeit: 08:50 täglich
7. `VO3LK3R ZeroFriction Release State v1.2`
   Zeit: 21:30 täglich
8. `VO3LK3R ZeroFriction Doctor v1.2`
   Zeit: 21:40 täglich
9. `VO3LK3R ZeroFriction Verify-All v1.2`
   Zeit: 21:50 täglich
10. `VO3LK3R ZeroFriction Status Board v1.2`
   Zeit: 22:00 täglich

## Kontrollbefehle
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1
```

## Wichtige Reports
- `logs/status_board_latest.md`
- `logs/scheduler_matrix_latest.md`
- `logs/schedule_vs_runtime_latest.md`

## Hinweis
- Die Kernbewertung (`overall_status`) basiert auf `critical_tasks_only`.
- Folge-Tasks liefern Zusatzsicht (Alert, Badge, Release, Doctor, Verify, Status Board).
