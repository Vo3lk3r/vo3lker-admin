param()

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$hookPath = Join-Path $repoRoot ".git\hooks\pre-commit"

if (Test-Path -LiteralPath $hookPath) {
  Remove-Item -LiteralPath $hookPath -Force
  Write-Host "Removed direct git pre-commit hook:"
  Write-Host $hookPath
} else {
  Write-Host "No pre-commit hook found:"
  Write-Host $hookPath
}
