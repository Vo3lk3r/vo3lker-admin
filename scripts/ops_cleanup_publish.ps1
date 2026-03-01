param(
    [ValidateSet("status", "finalize", "install-tasks", "uninstall-tasks", "refresh-report", "doctor", "backup-local-state", "overview")]
    [string]$Mode = "status"
)

$ErrorActionPreference = "Stop"

switch ($Mode) {
    "status" {
        & pwsh ./scripts/cleanup_publish_status.ps1
        exit $LASTEXITCODE
    }
    "finalize" {
        & pwsh ./scripts/finalize_cleanup_publish.ps1
        exit $LASTEXITCODE
    }
    "install-tasks" {
        & pwsh ./scripts/install_cleanup_publish_tasks.ps1
        exit $LASTEXITCODE
    }
    "uninstall-tasks" {
        & pwsh ./scripts/uninstall_cleanup_publish_tasks.ps1
        exit $LASTEXITCODE
    }
    "refresh-report" {
        & pwsh ./scripts/update_publish_readiness.ps1
        exit $LASTEXITCODE
    }
    "doctor" {
        & pwsh ./scripts/doctor_cleanup_publish.ps1
        exit $LASTEXITCODE
    }
    "backup-local-state" {
        & pwsh ./scripts/backup_local_state.ps1
        exit $LASTEXITCODE
    }
    "overview" {
        & pwsh ./scripts/overview_cleanup_publish.ps1
        exit $LASTEXITCODE
    }
}
