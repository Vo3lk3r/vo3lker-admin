param(
  [int]$RestartDelaySeconds = 7,
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "load-env.ps1") -RepoRoot $RepoRoot

$logDir = Join-Path $RepoRoot "logs\supervisor"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logFile = Join-Path $logDir ("telegram_{0}.log" -f $stamp)

function Write-Log {
  param([string]$Message)
  $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
  Add-Content -Path $logFile -Value $line -Encoding UTF8
  Write-Host $line
}

function Find-TelegramEntrypoint {
  param([string]$Root)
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
  $files = Get-ChildItem -Path $Root -Recurse -File -Include $patterns -ErrorAction SilentlyContinue |
    Where-Object {
      $_.FullName -notmatch "\\\.venv\\" -and
      $_.FullName -notmatch "\\src\\connectors\\" -and
      $_.Name -notmatch "mock|export|audit|token|test"
    } |
    Sort-Object FullName
  return $files | Select-Object -First 1
}

$entry = Find-TelegramEntrypoint -Root $RepoRoot
if (-not $entry) {
  Write-Log "Entrypoint not found. Skipping."
  exit 2
}

$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $py)) { $py = "python" }

Write-Log ("Using entrypoint: {0}" -f $entry.FullName)
Write-Log ("Using python: {0}" -f $py)

while ($true) {
  Write-Log "Starting telegram service..."
  try {
    & $py $entry.FullName 2>&1 | Tee-Object -FilePath $logFile -Append | Out-Host
    $code = $LASTEXITCODE
  } catch {
    $code = 1
    Write-Log ("Process crash: {0}" -f $_.Exception.Message)
  }
  Write-Log ("Service exited with code {0}. Restart in {1}s." -f $code, $RestartDelaySeconds)
  Start-Sleep -Seconds $RestartDelaySeconds
}
