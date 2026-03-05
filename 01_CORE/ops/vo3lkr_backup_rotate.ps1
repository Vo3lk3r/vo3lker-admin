param(
  [int]$Keep = 14,
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [string]$BackupRoot = "",
  [string]$Prefix = "snapshot_",
  [ValidateSet("DRYRUN","APPLY")] [string]$Mode = "DRYRUN"
)

$ErrorActionPreference = "Stop"

$delegate = Join-Path $Root "01_CORE\ops\backup_rotate.ps1"
if (-not (Test-Path -LiteralPath $delegate)) {
  throw "Delegate script missing: $delegate"
}

& pwsh -NoProfile -ExecutionPolicy Bypass -File $delegate -Keep $Keep -Root $Root -BackupRoot $BackupRoot -Prefix $Prefix -Mode $Mode
exit $LASTEXITCODE
