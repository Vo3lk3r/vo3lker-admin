param()

$ErrorActionPreference = "Continue"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$opsLogDir = Join-Path $repo "vo3lkr_local_system\logs\ops"
New-Item -ItemType Directory -Force -Path $opsLogDir | Out-Null

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$outLog = Join-Path $opsLogDir ("daily_health_task_" + $stamp + ".log")
$rcPath = Join-Path $opsLogDir "daily_health_task_last_exitcode.txt"

$runner = Join-Path $repo "vo3lkr_local_system\scripts\run_daily_health_report.ps1"
if (-not (Test-Path $runner)) {
  "Runner fehlt: $runner" | Set-Content -Encoding UTF8 $outLog
  "127" | Set-Content -Encoding UTF8 $rcPath
  exit 127
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $runner *> $outLog
$rc = $LASTEXITCODE

[string]$rc | Set-Content -Encoding UTF8 $rcPath
exit $rc
