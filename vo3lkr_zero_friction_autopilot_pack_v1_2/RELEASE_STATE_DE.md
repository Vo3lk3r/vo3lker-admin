# RELEASE STATE (v1.2)

Stand: 2026-02-22 17:22:33
overall_scope: critical_tasks_only
overall_status: ROT
generated_at: 2026-02-22 17:22:33
scheduler_healthy: False
scheduler_reason: FEHLER: Das System kann den angegebenen Pfad nicht finden.
verify_generated_at: 2026-02-22 17:22:33
verify_overall_gate: FAIL
verify_failed_steps: 4
verify_unexpected_failed_steps: 0
verify_planned_exit_code: 1
verify_include_ops_snapshot: True
verify_lock_max_minutes: 30
verify_force_unlock: False

## Aktive Task-Landschaft
- VO3LK3R ZeroFriction Status v1.2 | Critical=True | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Snapshot v1.2 | Critical=True | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Health Summary v1.2 | Critical=True | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction OPS Snapshot v1.2 | Critical=True | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Alert Guard v1.2 | Critical=False | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Status Badge v1.2 | Critical=False | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Release State v1.2 | Critical=False | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Doctor v1.2 | Critical=False | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Verify-All v1.2 | Critical=False | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction Status Board v1.2 | Critical=False | Found=False | LastResult=- | NextRun=-
- VO3LK3R ZeroFriction OPS Status Line v1.2 | Critical=False | Found=False | LastResult=- | NextRun=-

## Betriebsbefehle
1. Tagescheck: `powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1`
2. One-shot Lauf: `powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tasks_once.ps1`
3. Recovery: `powershell -ExecutionPolicy Bypass -File .\scripts\install_all_tasks.ps1`
4. Badge: `powershell -ExecutionPolicy Bypass -File .\scripts\print_status_badge.ps1`

## Wichtige Artefakte
- `START_HERE_DE.md`
- `docs/OPERATIONS_QUICKSTART_DE.md`
- `CHANGELOG_DE.md`
- `logs/task_check_latest.json`
- `logs/overall_status.txt`
- `logs/verify_latest.md`
- `logs/verify_latest.json`
- `logs/ops_summary_latest.json`
- `logs/scheduler_doctor_latest.md`
- `logs/ops_health_snapshot_latest.md`
- `logs/alerts_latest.md`
- `logs/status_badge_latest.txt`
- `logs/status_board_latest.md`
- `logs/scheduler_matrix_latest.md`
- `logs/schedule_vs_runtime_latest.md`

## Hinweis
- Kernbewertung ist `critical_tasks_only`.
- `Alert Guard` und `Status Badge` sind Folge-Tasks und beeinflussen `overall_status` nicht.
- Scheduler ist aktuell nicht verfuegbar: erst Scheduler-Diagnose ausfuehren.
- Diagnose: `powershell -ExecutionPolicy Bypass -File .\scripts\doctor_scheduler.ps1`
