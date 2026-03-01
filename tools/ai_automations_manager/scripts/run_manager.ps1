param(
  [string]$ConfigPath = ".\config\automations.yaml",
  [switch]$AutopilotOff
)

$ErrorActionPreference = "Stop"

if ($AutopilotOff) {
  $env:AUTOPILOT_OFF = "1"
}

if ($env:AUTOPILOT_OFF -eq "1") {
  Write-Host "AUTOPILOT_OFF=1 → Manager does nothing."
  exit 0
}

$managerRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$repoRoot = Resolve-Path (Join-Path $managerRoot "..\..")
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
$pythonExe = if (Test-Path -LiteralPath $venvPython) { $venvPython } else { "python" }

Push-Location $managerRoot
try {
  & $pythonExe -m src.automation_manager.main --once --config $ConfigPath
  exit $LASTEXITCODE
}
finally {
  Pop-Location
}
