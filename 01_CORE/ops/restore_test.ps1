param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [string]$SnapshotPath = "",
  [string]$RestoreTarget = "",
  [ValidateSet("DRYRUN","APPLY")] [string]$Mode = "DRYRUN"
)

$ErrorActionPreference = "Stop"

function Resolve-FullPath {
  param([Parameter(Mandatory = $true)][string]$Path)
  return [System.IO.Path]::GetFullPath($Path).TrimEnd('\\')
}

function Test-PathUnderOrEqual {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$BasePath
  )

  if (-not $Path.StartsWith($BasePath, [System.StringComparison]::OrdinalIgnoreCase)) {
    return $false
  }
  if ($Path.Length -eq $BasePath.Length) {
    return $true
  }
  return $Path[$BasePath.Length] -eq '\'
}

$rootFull = Resolve-FullPath -Path $Root
if (-not (Test-Path -LiteralPath $rootFull)) { throw "Root not found: $rootFull" }

$logDir = Join-Path $rootFull "04_OUTPUT\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Write-JsonLog {
  param([object]$Object,[string]$Name)
  $ts = Get-Date -Format "yyyyMMdd_HHmmss"
  $path = Join-Path $logDir ($Name + "_" + $ts + ".json")
  ($Object | ConvertTo-Json -Depth 8) | Set-Content -Encoding UTF8 -LiteralPath $path
  return $path
}

if ([string]::IsNullOrWhiteSpace($SnapshotPath)) {
  $backupRoot = Join-Path $rootFull "05_BACKUP"
  New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
  $snap = Get-ChildItem -LiteralPath $backupRoot -Directory -Force -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like "snapshot_*" } |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
  if (-not $snap) { throw "No snapshot_* found in 05_BACKUP." }
  $SnapshotPath = $snap.FullName
}

if ([string]::IsNullOrWhiteSpace($RestoreTarget)) {
  $RestoreTarget = Join-Path $rootFull "04_OUTPUT\restore_test"
}

$snapFull = Resolve-FullPath -Path $SnapshotPath
$restoreFull = Resolve-FullPath -Path $RestoreTarget

if (-not (Test-Path -LiteralPath $snapFull)) { throw "SnapshotPath not found: $snapFull" }
if (-not (Test-PathUnderOrEqual -Path $snapFull -BasePath $rootFull)) { throw "SnapshotPath outside Root. Blocked." }

$allowedRestoreBase = Resolve-FullPath -Path (Join-Path $rootFull "04_OUTPUT")
if (-not (Test-PathUnderOrEqual -Path $restoreFull -BasePath $allowedRestoreBase)) {
  throw "RestoreTarget must be inside 04_OUTPUT. Blocked."
}

New-Item -ItemType Directory -Force -Path $restoreFull | Out-Null

$testFiles = @(
  (Join-Path $snapFull "01_SYSTEM\CONTEXT.md"),
  (Join-Path $snapFull "01_CORE\ops\vo3lkr_policy_preflight.ps1")
)

$result = [ordered]@{
  ok = $true
  mode = $Mode
  snapshot = $snapFull
  restore_target = $restoreFull
  files = @($testFiles)
  copied = @()
  missing = @()
}

foreach ($file in $testFiles) {
  if (Test-Path -LiteralPath $file) {
    $dest = Join-Path $restoreFull (Split-Path -Leaf $file)
    if ($Mode -eq "APPLY") {
      Copy-Item -LiteralPath $file -Destination $dest -Force
      $result.copied += $dest
    }
  } else {
    $result.missing += $file
  }
}

$logPath = Write-JsonLog -Object $result -Name "restore_test"
Write-Output ("OK restore_test mode=" + $Mode + " copied=" + $result.copied.Count + " missing=" + $result.missing.Count + " log=" + $logPath)
exit 0
