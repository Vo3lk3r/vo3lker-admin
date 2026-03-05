param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$RunnerLog = Join-Path $Root "01_CORE\monitoring\logs\runner.log"
$Script = Join-Path $Root "01_CORE\monitoring\scripts\healthcheck.ps1"

try {
  & pwsh -NoProfile -File $Script
  $exitCode = $LASTEXITCODE
  if ($exitCode -eq 0) {
    Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) healthcheck OK exit=$exitCode"
    exit 0
  }

  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) healthcheck ERROR exit=$exitCode"
  exit $exitCode
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) healthcheck ERROR $($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
