param(
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "load-env.ps1") -RepoRoot $RepoRoot

$logDir = Join-Path $RepoRoot "logs\supervisor"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$reportPath = Join-Path $logDir ("health_report_{0}.txt" -f $stamp)

function Has-Env([string]$Key) {
  return -not [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($Key, "Process"))
}

function Find-TelegramEntrypoint([string]$Root) {
  $explicit = $env:TELEGRAM_ENTRYPOINT
  if (-not [string]::IsNullOrWhiteSpace($explicit)) {
    $explicitPath = if ([System.IO.Path]::IsPathRooted($explicit)) { $explicit } else { Join-Path $Root $explicit }
    if (Test-Path -LiteralPath $explicitPath) {
      return Get-Item -LiteralPath $explicitPath
    }
  }

  $botBridge = Join-Path $Root "scripts\telegram_bot_bridge.py"
  if (-not [string]::IsNullOrWhiteSpace($env:TELEGRAM_BOT_TOKEN) -and (Test-Path -LiteralPath $botBridge)) {
    return Get-Item -LiteralPath $botBridge
  }

  $preferred = Join-Path $Root "scripts\telegram_control_plane_service.py"
  if (Test-Path -LiteralPath $preferred) {
    return Get-Item -LiteralPath $preferred
  }

  $patterns = @("telegram*.py", "*telegram*.py")
  return Get-ChildItem -Path $Root -Recurse -File -Include $patterns -ErrorAction SilentlyContinue |
    Where-Object {
      $_.FullName -notmatch "\\\.venv\\" -and
      $_.FullName -notmatch "\\src\\connectors\\" -and
      $_.Name -notmatch "mock|export|audit|token|test"
    } |
    Sort-Object FullName |
    Select-Object -First 1
}

function Is-SupervisorRunning([string]$ScriptName) {
  $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -and $_.CommandLine -match [Regex]::Escape($ScriptName)
  }
  return ($procs.Count -gt 0)
}

function Latest-Log([string]$Prefix) {
  $f = Get-ChildItem -Path $logDir -File -Filter ("{0}_*.log" -f $Prefix) -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
  if ($f) { return $f.FullName }
  return ""
}

$telegramEntry = Find-TelegramEntrypoint -Root $RepoRoot
$autopilotEntry = Join-Path $RepoRoot "tools\gitguardian_autopilot\guardian.py"
$dashboardEntry = Join-Path $RepoRoot "dashboard\backend\main.py"

$envCheck = [ordered]@{
  VO3LK3R_ENV_KERNEL = (Has-Env "VO3LK3R_ENV_KERNEL")
  PUBLISH_GUARD = (Has-Env "PUBLISH_GUARD")
  ALLOW_PUBLIC_PUBLISH = (Has-Env "ALLOW_PUBLIC_PUBLISH")
  AUTOPILOT_MODE = (Has-Env "AUTOPILOT_MODE")
  TELEGRAM_BOT_TOKEN = (Has-Env "TELEGRAM_BOT_TOKEN")
  YOUTUBE_CLIENT_ID = (Has-Env "YOUTUBE_CLIENT_ID")
  YOUTUBE_CLIENT_SECRET = (Has-Env "YOUTUBE_CLIENT_SECRET")
  YOUTUBE_REFRESH_TOKEN = (Has-Env "YOUTUBE_REFRESH_TOKEN")
}

$runCheck = [ordered]@{
  telegram_supervisor = (Is-SupervisorRunning "supervisor-telegram.ps1")
  autopilot_supervisor = (Is-SupervisorRunning "supervisor-autopilot.ps1")
  dashboard_supervisor = (Is-SupervisorRunning "supervisor-dashboard.ps1")
}

$logs = [ordered]@{
  telegram_latest = (Latest-Log "telegram")
  autopilot_latest = (Latest-Log "autopilot")
  dashboard_latest = (Latest-Log "dashboard")
}

$telegramEntryText = if ($telegramEntry) { $telegramEntry.FullName } else { "not found" }
$autopilotEntryText = if (Test-Path -LiteralPath $autopilotEntry) { $autopilotEntry } else { "not found" }
$dashboardEntryText = if (Test-Path -LiteralPath $dashboardEntry) { $dashboardEntry } else { "not found" }

$fail = @()
if (-not (Test-Path -LiteralPath $autopilotEntry)) { $fail += "Autopilot entrypoint missing" }
if (-not $runCheck.autopilot_supervisor) { $fail += "Autopilot supervisor not running" }
if ($telegramEntry -and $envCheck.TELEGRAM_BOT_TOKEN -and -not $runCheck.telegram_supervisor) {
  $fail += "Telegram supervisor not running"
}
if (($env:PUBLISH_GUARD + "").ToUpperInvariant() -eq "OFF") {
  $fail += "Publish guard is OFF"
}

$summary = if ($fail.Count -eq 0) { "PASS" } else { "FAIL" }

$lines = New-Object System.Collections.Generic.List[string]
$lines.Add(("Health Report: {0}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss")))
$lines.Add(("RepoRoot: {0}" -f $RepoRoot))
$lines.Add("")
$lines.Add("Env keys present (true/false):")
$envCheck.GetEnumerator() | ForEach-Object { $lines.Add(("  - {0}: {1}" -f $_.Key, $_.Value)) }
$lines.Add("")
$lines.Add("Entrypoints detected:")
$lines.Add(("  - telegram: {0}" -f $telegramEntryText))
$lines.Add(("  - autopilot: {0}" -f $autopilotEntryText))
$lines.Add(("  - dashboard: {0}" -f $dashboardEntryText))
$lines.Add("")
$lines.Add("Supervisors running:")
$runCheck.GetEnumerator() | ForEach-Object { $lines.Add(("  - {0}: {1}" -f $_.Key, $_.Value)) }
$lines.Add("")
$lines.Add("Latest logs:")
$logs.GetEnumerator() | ForEach-Object { $lines.Add(("  - {0}: {1}" -f $_.Key, ($(if ($_.Value) { $_.Value } else { "none" })))) }
$lines.Add("")
$lines.Add(("Summary: {0}" -f $summary))
if ($fail.Count -gt 0) {
  $lines.Add("Failures:")
  $fail | ForEach-Object { $lines.Add(("  - {0}" -f $_)) }
}

$lines -join [Environment]::NewLine | Set-Content -Path $reportPath -Encoding UTF8
Get-Content -Path $reportPath
