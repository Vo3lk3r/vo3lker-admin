param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [string]$TaskName = "VO3LK3R_DAILY_BACKUP",
  [string]$Time = "02:30",
  [int]$Keep = 14,
  [string]$ApprovalToken = "",
  [switch]$DryRun,
  [switch]$Unregister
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

$allowedRoot = Resolve-FullPath -Path "C:\Users\volke\Vo3lk3r"
$rootFull = Resolve-FullPath -Path $Root
if ($rootFull -ne $allowedRoot) { throw "Root must equal $allowedRoot" }

if ($Keep -lt 0) { throw "Keep must be >= 0" }
if ($ApprovalToken -ne "APPROVE_DESTRUCTIVE_STEP") {
  throw "Missing or invalid ApprovalToken. Expected APPROVE_DESTRUCTIVE_STEP."
}

if ($Time -notmatch '^([01]\d|2[0-3]):([0-5]\d)$') {
  throw "Invalid Time format. Use HH:mm (24h), e.g. 02:30"
}
$hh = [int]$Matches[1]
$mm = [int]$Matches[2]

$logDir = Join-Path $rootFull "04_OUTPUT\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$logFile = Join-Path $logDir "task_scheduler_backup.json"

$dailyScript = Join-Path $rootFull "01_CORE\ops\vo3lkr_backup_daily.ps1"
if (-not (Test-Path -LiteralPath $dailyScript)) { throw "Missing: $dailyScript" }
if (-not (Test-PathUnderOrEqual -Path (Resolve-FullPath -Path $dailyScript) -BasePath $rootFull)) {
  throw "Daily script outside root blocked."
}

if ($Unregister) {
  try {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
    $payload = [ordered]@{ ok = $true; action = 'unregister'; task_name = $TaskName; time = (Get-Date -Format o) }
    ($payload | ConvertTo-Json -Depth 6) | Set-Content -LiteralPath $logFile -Encoding UTF8
    Write-Output "OK task_uninstalled name=$TaskName"
    exit 0
  } catch {
    $payload = [ordered]@{ ok = $false; action = 'unregister'; task_name = $TaskName; error = $_.Exception.Message; time = (Get-Date -Format o) }
    ($payload | ConvertTo-Json -Depth 6) | Set-Content -LiteralPath $logFile -Encoding UTF8
    Write-Warning "Task uninstall blocked or not found: $($payload.error)"
    exit 1
  }
}

$actionArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$dailyScript`" -Root `"$rootFull`" -Keep $Keep -ApprovalToken $ApprovalToken"
$at = (Get-Date).Date.AddHours($hh).AddMinutes($mm)

$preview = [ordered]@{
  ok = $true
  action = 'register'
  dry_run = [bool]$DryRun
  task_name = $TaskName
  time = $Time
  keep = $Keep
  root = $rootFull
  command = "pwsh.exe $actionArgs"
  generated_at = (Get-Date -Format o)
}

if ($DryRun) {
  ($preview | ConvertTo-Json -Depth 8) | Set-Content -LiteralPath $logFile -Encoding UTF8
  Write-Output "OK task_preview name=$TaskName time=$Time keep=$Keep log=$logFile"
  exit 0
}

try {
  $action = New-ScheduledTaskAction -Execute "pwsh.exe" -Argument $actionArgs
  $trigger = New-ScheduledTaskTrigger -Daily -At $at
  Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -RunLevel Highest -Force | Out-Null
  ($preview | ConvertTo-Json -Depth 8) | Set-Content -LiteralPath $logFile -Encoding UTF8
  Write-Output "OK task_installed name=$TaskName time=$Time keep=$Keep"
  exit 0
} catch {
  $payload = [ordered]@{
    ok = $false
    action = 'register'
    task_name = $TaskName
    time = $Time
    keep = $Keep
    error = $_.Exception.Message
    hint = 'Run in elevated PowerShell if access is denied.'
    generated_at = (Get-Date -Format o)
  }
  ($payload | ConvertTo-Json -Depth 8) | Set-Content -LiteralPath $logFile -Encoding UTF8
  Write-Warning "Task installation blocked: $($payload.error)"
  exit 1
}
