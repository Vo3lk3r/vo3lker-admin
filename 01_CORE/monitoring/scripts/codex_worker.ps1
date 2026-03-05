param(
  [Parameter(Mandatory = $true)]
  [string]$TaskJson
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$LogsDir = Join-Path $MonitoringRoot "logs"
$RunnerLog = Join-Path $LogsDir "runner.log"
$PatchDir = Join-Path $MonitoringRoot "data\patchsets"

New-Item -ItemType Directory -Force -Path $PatchDir | Out-Null

try {
  $task = $TaskJson | ConvertFrom-Json -Depth 20
  $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
  $patchFile = Join-Path $PatchDir ("codex_patch_" + $stamp + ".txt")

  $content = @(
    "Codex Worker Stub",
    "task_id=$($task.id)",
    "title=$($task.title)",
    "type=$($task.type)",
    "created_at=$($task.created_at)",
    "note=safe local stub, no external network"
  ) -join "`n"

  Set-Content -Path $patchFile -Value $content -Encoding UTF8
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) event=codex_worker task_id=$($task.id) status=done patch=$patchFile"
  Write-Output "codex_worker done: $patchFile"
  exit 0
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) event=codex_worker status=error message=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
