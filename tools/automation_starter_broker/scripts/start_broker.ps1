param(
  [int]$Port = 8787
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
$pythonExe = if (Test-Path -LiteralPath $venvPython) { $venvPython } else { "python" }
$brokerRoot = Resolve-Path (Join-Path $PSScriptRoot "..")

Write-Host "Starting automation starter broker on http://127.0.0.1:$Port" -ForegroundColor Cyan
Write-Host "Broker root: $brokerRoot" -ForegroundColor DarkGray
Write-Host "Python: $pythonExe" -ForegroundColor DarkGray

Push-Location $brokerRoot
try {
  & $pythonExe -m uvicorn broker.app:app --host 127.0.0.1 --port $Port --log-level info
}
finally {
  Pop-Location
}
