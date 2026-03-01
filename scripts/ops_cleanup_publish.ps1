param(
    [ValidateSet("status", "finalize", "install-tasks", "uninstall-tasks", "refresh-report", "doctor", "doctor-json", "backup-local-state", "overview", "overview-json", "session-runner", "session-runner-json")]
    [string]$Mode = "status",
    [ValidateSet("minimal", "full")]
    [string]$RunnerMode = "minimal",
    [string]$ApprovalToken = "",
    [string]$ApprovalFile = "reports/stability_core/CODEX_APPROVAL_TOKEN.txt",
    [switch]$WaitForApproval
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
    "doctor-json" {
        & pwsh ./scripts/doctor_cleanup_publish.ps1 -Json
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
    "overview-json" {
        & pwsh ./scripts/overview_cleanup_publish.ps1 -Json
        exit $LASTEXITCODE
    }
    "session-runner" {
        $args = @(
            "-Mode", $RunnerMode,
            "-ApprovalFile", $ApprovalFile
        )
        if ($ApprovalToken) { $args += @("-ApprovalToken", $ApprovalToken) }
        if ($WaitForApproval) { $args += "-WaitForApproval" }
        & pwsh ./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1 @args
        exit $LASTEXITCODE
    }
    "session-runner-json" {
        $args = @(
            "-Mode", $RunnerMode,
            "-ApprovalFile", $ApprovalFile,
            "-Json"
        )
        if ($ApprovalToken) { $args += @("-ApprovalToken", $ApprovalToken) }
        if ($WaitForApproval) { $args += "-WaitForApproval" }
        & pwsh ./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1 @args
        exit $LASTEXITCODE
    }
}
