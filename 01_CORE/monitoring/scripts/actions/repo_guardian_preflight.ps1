param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$RunnerLog = Join-Path $MonitoringRoot "logs\runner.log"
$Script = Join-Path $Root "tools\repo_guardian\repo_guardian.ps1"

if (-not (Test-Path $Script)) {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=repo_guardian_preflight result=not_installed"
  Write-Output "repo_guardian not installed"
  exit 0
}

try {
  & pwsh -NoProfile -File $Script -Mode preflight
  $exitCode = $LASTEXITCODE
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=repo_guardian_preflight exit=$exitCode"
  exit $exitCode
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=repo_guardian_preflight error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
