param(
  [string]$PatchId = "2026-03-04_v4_example",
  [string]$ApprovalToken = ""
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$RunnerLog = Join-Path $MonitoringRoot "logs\runner.log"
$Script = Join-Path $MonitoringRoot "scripts\patch_apply.ps1"

try {
  $out = & pwsh -NoProfile -File $Script -Mode apply -PatchId $PatchId -ApprovalToken $ApprovalToken
  $exitCode = $LASTEXITCODE
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=patch_apply patch_id=$PatchId exit=$exitCode"
  $out
  exit $exitCode
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=patch_apply patch_id=$PatchId error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
