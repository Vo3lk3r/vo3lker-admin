param(
    [string]$Date = ""
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Date)) {
    $Date = Get-Date -Format "yyyy-MM-dd"
}

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "[1/4] Schreibe Daily Status..."
pwsh -File ".\tools\revenue_daily_status_write.ps1" -Date $Date

Write-Host "[2/4] Schreibe Decision Summary..."
pwsh -File ".\tools\revenue_decision_summary_write.ps1" -Date $Date

Write-Host "[3/4] GitGuardian Scan..."
if (Test-Path ".venv\Scripts\python.exe") {
    .\.venv\Scripts\python.exe ".\tools\gitguardian_autopilot\guardian.py" scan
} else {
    python ".\tools\gitguardian_autopilot\guardian.py" scan
}

Write-Host "[4/4] GitGuardian Run-Once..."
if (Test-Path ".venv\Scripts\python.exe") {
    .\.venv\Scripts\python.exe ".\tools\gitguardian_autopilot\guardian.py" run-once
} else {
    python ".\tools\gitguardian_autopilot\guardian.py" run-once
}

Write-Host "Fertig: PREPARATION DAILY RUN abgeschlossen."
