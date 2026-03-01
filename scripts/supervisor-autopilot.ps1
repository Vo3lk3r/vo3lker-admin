param(
  [int]$RestartDelaySeconds = 7,
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "load-env.ps1") -RepoRoot $RepoRoot

$logDir = Join-Path $RepoRoot "logs\supervisor"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logFile = Join-Path $logDir ("autopilot_{0}.log" -f $stamp)

function Write-Log {
  param([string]$Message)
  $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
  Add-Content -Path $logFile -Value $line -Encoding UTF8
  Write-Host $line
}

$guardian = Join-Path $RepoRoot "tools\gitguardian_autopilot\guardian.py"
if (-not (Test-Path -LiteralPath $guardian)) {
  Write-Log "Entrypoint not found. Skipping."
  exit 2
}

$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $py)) { $py = "python" }

Write-Log ("Using entrypoint: {0}" -f $guardian)
Write-Log ("Using python: {0}" -f $py)

while ($true) {
  Write-Log "Starting autopilot daemon..."
  try {
    & $py $guardian daemon 2>&1 | Tee-Object -FilePath $logFile -Append | Out-Host
    $code = $LASTEXITCODE
  } catch {
    $code = 1
    Write-Log ("Process crash: {0}" -f $_.Exception.Message)
  }
  Write-Log ("Service exited with code {0}. Restart in {1}s." -f $code, $RestartDelaySeconds)
  Start-Sleep -Seconds $RestartDelaySeconds
}
