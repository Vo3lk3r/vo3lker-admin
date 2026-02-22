# HANDOVER (v1.2)

## Zielbild
Lokales, sicheres ZeroFriction-Betriebsset mit automatischen Checks, Snapshots, Statusdateien und klarer Recovery-Route.

## Architektur in Kurzform
- Kernbewertung: `critical_tasks_only`
  - Kritisch: Status, Snapshot, Health Summary, OPS Snapshot
- Folge-Tasks:
  - Alert Guard, Status Badge, Release State, Doctor, Verify-All, Status Board
- Hauptstatus:
  - `logs/overall_status.txt` (`GRUEN|GELB|ROT`)
  - Detail: `logs/task_check_latest.json`

## Aktive Tasks (10)
1. `VO3LK3R ZeroFriction Status v1.2`
2. `VO3LK3R ZeroFriction Snapshot v1.2`
3. `VO3LK3R ZeroFriction Health Summary v1.2`
4. `VO3LK3R ZeroFriction OPS Snapshot v1.2`
5. `VO3LK3R ZeroFriction Alert Guard v1.2`
6. `VO3LK3R ZeroFriction Status Badge v1.2`
7. `VO3LK3R ZeroFriction Release State v1.2`
8. `VO3LK3R ZeroFriction Doctor v1.2`
9. `VO3LK3R ZeroFriction Verify-All v1.2`
10. `VO3LK3R ZeroFriction Status Board v1.2`

## Tägliche Bedienung
1. Check:
`powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1`
2. Badge:
`powershell -ExecutionPolicy Bypass -File .\scripts\print_status_badge.ps1`
3. Doctor:
`powershell -ExecutionPolicy Bypass -File .\scripts\doctor_all.ps1`
4. Verify-All:
`powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1`

## Notfallpfad
1. One-shot Neustart:
`powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tasks_once.ps1`
2. Falls nötig Voll-Reinstall:
`powershell -ExecutionPolicy Bypass -File .\scripts\install_all_tasks.ps1`
3. Recheck:
`powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1`

## Wichtige Dateien
- `START_HERE_DE.md`
- `RELEASE_STATE_DE.md`
- `CHANGELOG_DE.md`
- `docs/OPERATIONS_QUICKSTART_DE.md`
- `logs/task_check_latest.json`
- `logs/overall_status.txt`
- `logs/doctor_latest.md`
- `logs/status_board_latest.md`
- `logs/scheduler_matrix_latest.md`
- `logs/schedule_vs_runtime_latest.md`

## Übergaberegel
- Wenn `overall_status=GRUEN`: Betrieb stabil.
- Wenn `overall_status!=GRUEN`: Notfallpfad ausführen, dann erneut prüfen.
