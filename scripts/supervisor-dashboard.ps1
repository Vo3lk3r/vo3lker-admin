param(
  [int]$RestartDelaySeconds = 7,
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "load-env.ps1") -RepoRoot $RepoRoot

$logDir = Join-Path $RepoRoot "logs\supervisor"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logFile = Join-Path $logDir ("dashboard_{0}.log" -f $stamp)

function Write-Log {
  param([string]$Message)
  $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
  Add-Content -Path $logFile -Value $line -Encoding UTF8
  Write-Host $line
}

$backendMain = Join-Path $RepoRoot "dashboard\backend\main.py"
if (-not (Test-Path -LiteralPath $backendMain)) {
  Write-Log "Entrypoint not found. Skipping."
  exit 2
}

$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $py)) { $py = "python" }

$workDir = Join-Path $RepoRoot "dashboard\backend"

Write-Log ("Using entrypoint: {0}" -f $backendMain)
Write-Log ("Using python: {0}" -f $py)

while ($true) {
  Write-Log "Starting dashboard service..."
  Push-Location $workDir
  try {
    & $py -m uvicorn main:app --host 127.0.0.1 --port 8787 2>&1 | Tee-Object -FilePath $logFile -Append | Out-Host
    $code = $LASTEXITCODE
  } catch {
    $code = 1
    Write-Log ("Process crash: {0}" -f $_.Exception.Message)
  } finally {
    Pop-Location
  }
  Write-Log ("Service exited with code {0}. Restart in {1}s." -f $code, $RestartDelaySeconds)
  Start-Sleep -Seconds $RestartDelaySeconds
}
