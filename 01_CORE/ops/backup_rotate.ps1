param(
  [int]$Keep = 14,
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [string]$BackupRoot = "",
  [string]$Prefix = "snapshot_",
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

if ($Keep -lt 0) { throw "Keep must be >= 0" }
if ($Prefix -match '[\\/:*?"<>|]') { throw "Invalid Prefix" }

$rootFull = Resolve-FullPath -Path $Root
if (-not (Test-Path -LiteralPath $rootFull)) { throw "Root not found: $rootFull" }

if ([string]::IsNullOrWhiteSpace($BackupRoot)) {
  $BackupRoot = Join-Path $rootFull "05_BACKUP"
}
$backupFull = Resolve-FullPath -Path $BackupRoot

if (-not (Test-PathUnderOrEqual -Path $backupFull -BasePath $rootFull)) {
  throw "BackupRoot outside Root. Blocked."
}

New-Item -ItemType Directory -Force -Path $backupFull | Out-Null

$logDir = Join-Path $rootFull "04_OUTPUT\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Write-JsonLog {
  param([object]$Object,[string]$Name)
  $ts = Get-Date -Format "yyyyMMdd_HHmmss"
  $path = Join-Path $logDir ($Name + "_" + $ts + ".json")
  ($Object | ConvertTo-Json -Depth 8) | Set-Content -Encoding UTF8 -LiteralPath $path
  return $path
}

$targets = @(Get-ChildItem -LiteralPath $backupFull -Directory -Force -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -like ($Prefix + "*") } |
  Sort-Object LastWriteTime -Descending)

$keepSet = @($targets | Select-Object -First $Keep)
$deleteSet = @($targets | Select-Object -Skip $Keep)

$result = [ordered]@{
  ok = $true
  mode = $Mode
  keep = $Keep
  backupRoot = $backupFull
  prefix = $Prefix
  found = @($targets.Name)
  keep_dirs = @($keepSet.FullName)
  delete_dirs = @($deleteSet.FullName)
  deleted = @()
}

if ($Mode -eq "APPLY") {
  foreach ($dir in $deleteSet) {
    $targetPath = Resolve-FullPath -Path $dir.FullName
    if (-not (Test-PathUnderOrEqual -Path $targetPath -BasePath $backupFull)) {
      throw "Delete guard triggered (outside backup root): $targetPath"
    }
    if ($dir.Name -notlike ($Prefix + "*")) {
      throw "Delete guard triggered (prefix mismatch): $targetPath"
    }

    Remove-Item -LiteralPath $targetPath -Recurse -Force
    $result.deleted += $targetPath
  }
}

$logPath = Write-JsonLog -Object $result -Name "backup_rotate"
Write-Output ("OK backup_rotate mode=" + $Mode + " keep=" + $Keep + " deleted=" + $result.deleted.Count + " log=" + $logPath)
exit 0


