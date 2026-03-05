param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$RunnerLog = Join-Path $Root "01_CORE\monitoring\logs\runner.log"
$ModulePath = Join-Path $Root "01_CORE\ops\modules\vo3lkr_snapshot.psm1"
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$target = Join-Path $Root ("05_BACKUP\dashboard_snapshot_" + $stamp)

try {
  Import-Module -Force $ModulePath
  $stats = Copy-Vo3lkrSnapshotSafe -Root $Root -SnapshotTarget $target -Mode "APPLY"
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) backup OK target=$target files=$($stats.FilesCopied)"
  $stats | ConvertTo-Json -Depth 6 -Compress
  exit 0
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) backup ERROR $($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
