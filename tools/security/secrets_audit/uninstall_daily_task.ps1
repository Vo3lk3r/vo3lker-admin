param(
  [string]$TaskName = "Vo3lk3r-SecretsAudit-Daily"
)

$ErrorActionPreference = "Stop"

schtasks /Delete /TN $TaskName /F | Out-Null
$code = $LASTEXITCODE
if ($code -ne 0) {
  throw "Task delete failed (exit=$code). If task does not exist, verify name: $TaskName"
}

Write-Host "Task removed."
Write-Host "TASK_NAME=$TaskName"

