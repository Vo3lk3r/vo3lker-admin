param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$RunnerLog = Join-Path $Root "01_CORE\monitoring\logs\runner.log"
$Script = Join-Path $Root "tools\repo_guardian\repo_guardian.ps1"

try {
  & pwsh -NoProfile -File $Script -Mode preflight
  $exitCode = $LASTEXITCODE
  if ($exitCode -eq 0) {
    Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) repo_guardian_preflight OK exit=$exitCode"
    exit 0
  }

  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) repo_guardian_preflight ERROR exit=$exitCode"
  exit $exitCode
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) repo_guardian_preflight ERROR $($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
