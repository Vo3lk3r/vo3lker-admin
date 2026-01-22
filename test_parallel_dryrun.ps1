
function Get-VenvPythonPath {
  param([string]$RepoRoot)
  $p = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  if (-not (Test-Path $p)) {
    # Fallback for test environment if venv missing
    $p = Join-Path $RepoRoot "mock_python.exe"
    New-Item -ItemType File -Path $p -Force | Out-Null
  }
  return $p
}

# Import module
Import-Module ./tools/modules/AutopilotModule.psm1 -Force

$repoRoot = Get-Location

Write-Host "--- Testing Sequential (Default) ---"
Invoke-Autopilot -RepoRoot $repoRoot -Vo3lkrRoot $repoRoot -DryRun -Daily -Content -ComplianceSnapshot -Statepack

Write-Host "`n--- Testing Parallel ---"
Invoke-Autopilot -RepoRoot $repoRoot -Vo3lkrRoot $repoRoot -DryRun -Daily -Content -ComplianceSnapshot -Statepack -Parallel

# Cleanup
if (Test-Path "./mock_python.exe") { Remove-Item "./mock_python.exe" }
