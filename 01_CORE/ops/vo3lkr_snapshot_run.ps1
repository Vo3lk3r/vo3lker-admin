param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [string]$SnapshotTarget = "",
  [ValidateSet("DRYRUN", "APPLY")][string]$Mode = "DRYRUN",
  [string[]]$AdditionalExcludes = @()
)

$ErrorActionPreference = "Stop"

function Resolve-FullPath {
  param([Parameter(Mandatory = $true)][string]$Path)
  return [System.IO.Path]::GetFullPath($Path).TrimEnd('\')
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

$allowedRoot = Resolve-FullPath -Path "C:\Users\volke\Vo3lk3r"
$rootPath = Resolve-FullPath -Path $Root
if ($rootPath -ne $allowedRoot) {
  throw "Root muss exakt $allowedRoot sein. Erhalten: $rootPath"
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
if ([string]::IsNullOrWhiteSpace($SnapshotTarget)) {
  $SnapshotTarget = Join-Path $allowedRoot "05_BACKUP\snapshot_$timestamp"
}
$snapshotPath = Resolve-FullPath -Path $SnapshotTarget
if (-not (Test-PathUnderOrEqual -Path $snapshotPath -BasePath $allowedRoot)) {
  throw "SnapshotTarget ausserhalb Root ist nicht erlaubt: $snapshotPath"
}

$modulePath = Join-Path $allowedRoot "01_CORE\ops\modules\vo3lkr_snapshot.psm1"
if (-not (Test-Path -LiteralPath $modulePath)) {
  throw "Snapshot-Modul nicht gefunden: $modulePath"
}

$logRoot = Join-Path $allowedRoot "04_OUTPUT\logs"
New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
$logFile = Join-Path $logRoot "snapshot_$timestamp.json"

$policyExcludes = @(
  (Join-Path $allowedRoot "01_SYSTEM\SECRETS"),
  (Join-Path $allowedRoot "05_BACKUP"),
  (Join-Path $allowedRoot "04_OUTPUT\logs")
)

$allExcludes = New-Object System.Collections.Generic.List[string]
foreach ($item in $policyExcludes) {
  $allExcludes.Add((Resolve-FullPath -Path $item)) | Out-Null
}
foreach ($item in $AdditionalExcludes) {
  if ([string]::IsNullOrWhiteSpace($item)) { continue }
  $resolved = Resolve-FullPath -Path $item
  if (-not (Test-PathUnderOrEqual -Path $resolved -BasePath $allowedRoot)) {
    throw "AdditionalExclude ausserhalb Root ist nicht erlaubt: $resolved"
  }
  $allExcludes.Add($resolved) | Out-Null
}

try {
  Import-Module $modulePath -Force -ErrorAction Stop
  $stats = Copy-Vo3lkrSnapshotSafe -Root $allowedRoot -SnapshotTarget $snapshotPath -Mode $Mode -AdditionalExcludes $allExcludes.ToArray()

  $result = [pscustomobject]@{
    ok = $true
    mode = $Mode
    root = $allowedRoot
    snapshot_target = $snapshotPath
    excludes = $allExcludes.ToArray()
    files_copied = $stats.FilesCopied
    directories_created = $stats.DirectoriesCreated
    generated_at = (Get-Date).ToString("o")
  }
  $result | ConvertTo-Json -Depth 8 | Set-Content -Path $logFile -Encoding UTF8
  $result | ConvertTo-Json -Depth 8
  exit 0
}
catch {
  $errorResult = [pscustomobject]@{
    ok = $false
    mode = $Mode
    root = $allowedRoot
    snapshot_target = $snapshotPath
    excludes = $allExcludes.ToArray()
    error = $_.Exception.Message
    generated_at = (Get-Date).ToString("o")
  }
  $errorResult | ConvertTo-Json -Depth 8 | Set-Content -Path $logFile -Encoding UTF8
  $errorResult | ConvertTo-Json -Depth 8
  exit 1
}
