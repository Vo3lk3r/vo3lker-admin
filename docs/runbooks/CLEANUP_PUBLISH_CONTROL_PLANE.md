# Cleanup Publish Control Plane

## Entry Points
- Status (GO/NO-GO):  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode status`
- Finalize (preflight + push + PR):  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode finalize`
- Install tasks:  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode install-tasks`
- Uninstall tasks:  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode uninstall-tasks`
- Refresh reports only:  
  `pwsh ./scripts/refresh_cleanup_control_plane.ps1`
- Doctor diagnostics:  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode doctor`
- Doctor diagnostics (JSON):  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode doctor-json`
- Backup local state snapshot:  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode backup-local-state`
- One-shot overview:  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode overview`
- One-shot overview (JSON):  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode overview-json`
- Session runner (minimal, wartet ohne Token):  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode session-runner -RunnerMode minimal`
- Session runner (execute mit Token):  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode session-runner -RunnerMode minimal -ApprovalToken "APPROVED: EXECUTE"`
- Session runner (JSON):  
  `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode session-runner-json -RunnerMode minimal`

## Generated Reports
- `reports/stability_core/PUBLISH_READINESS_2026-03-01.md`
- `reports/stability_core/CLEANUP_DELIVERY_MANIFEST_2026-03-01.md`
- `reports/stability_core/CLEANUP_EXECUTION_STATUS_2026-03-01.md`

## Online Finalization
1. `gh auth login -h github.com`
2. `pwsh ./scripts/ops_cleanup_publish.ps1 -Mode finalize`
