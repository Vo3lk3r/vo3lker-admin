param(
  [Parameter(Mandatory = $true)][string]$Command
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$Guardian = Join-Path $RepoRoot "tools\gitguardian_autopilot\guardian.py"

if (-not (Test-Path $Guardian)) {
  Write-Host "Fehler: guardian.py nicht gefunden unter $Guardian"
  exit 1
}

Set-Location -Path $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
  & $VenvPython $Guardian $Command
  exit $LASTEXITCODE
}

& python $Guardian $Command
exit $LASTEXITCODE
