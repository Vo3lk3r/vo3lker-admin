param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [int]$Keep = 14,
  [string]$ApprovalToken = ""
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

function Write-JsonLog {
  param([object]$Object,[string]$Name,[string]$LogDir)
  $ts = Get-Date -Format "yyyyMMdd_HHmmss"
  $path = Join-Path $LogDir ($Name + "_" + $ts + ".json")
  ($Object | ConvertTo-Json -Depth 10) | Set-Content -Encoding UTF8 -LiteralPath $path
  return $path
}

if ($Keep -lt 0) { throw "Keep must be >= 0" }

$rootFull = Resolve-FullPath -Path $Root
$allowedRoot = Resolve-FullPath -Path "C:\Users\volke\Vo3lk3r"
if ($rootFull -ne $allowedRoot) { throw "Root must equal $allowedRoot" }

$logDir = Join-Path $rootFull "04_OUTPUT\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$snapTarget = Join-Path $rootFull ("05_BACKUP\snapshot_" + $ts)

$preflight = Join-Path $rootFull "01_CORE\ops\vo3lkr_policy_preflight.ps1"
$snapshot = Join-Path $rootFull "01_CORE\ops\vo3lkr_snapshot_run.ps1"
$rotate = Join-Path $rootFull "01_CORE\ops\vo3lkr_backup_rotate.ps1"

foreach ($script in @($preflight,$snapshot,$rotate)) {
  if (-not (Test-Path -LiteralPath $script)) { throw "Required script missing: $script" }
  $scriptFull = Resolve-FullPath -Path $script
  if (-not (Test-PathUnderOrEqual -Path $scriptFull -BasePath $rootFull)) {
    throw "Script outside root blocked: $scriptFull"
  }
}

$run = [ordered]@{
  ok = $false
  root = $rootFull
  snapshot_target = $snapTarget
  keep = $Keep
  steps = @()
  generated_at = (Get-Date -Format o)
}

# Step 1: preflight
$run.steps += [ordered]@{ step = "preflight"; script = $preflight }
& pwsh -NoProfile -ExecutionPolicy Bypass -File $preflight | Out-Null

# Step 2: snapshot apply
$run.steps += [ordered]@{ step = "snapshot"; script = $snapshot; mode = "APPLY"; target = $snapTarget }
& pwsh -NoProfile -ExecutionPolicy Bypass -File $snapshot -Mode APPLY -SnapshotTarget $snapTarget | Out-Null

# Step 3: rotate apply (destructive => approval token required)
if ($ApprovalToken -ne "APPROVE_DESTRUCTIVE_STEP") {
  throw "Missing or invalid ApprovalToken for rotate APPLY."
}
$run.steps += [ordered]@{ step = "rotate"; script = $rotate; mode = "APPLY"; keep = $Keep }
& pwsh -NoProfile -ExecutionPolicy Bypass -File $rotate -Mode APPLY -Keep $Keep -Root $rootFull | Out-Null

$run.ok = $true
$logPath = Write-JsonLog -Object $run -Name "backup_daily" -LogDir $logDir
Write-Output ("OK backup_daily snapshot=" + $snapTarget + " keep=" + $Keep + " log=" + $logPath)
exit 0
