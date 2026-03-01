param(
    [string]$Branch = "chore/cleanup-quality-gate-basis",
    [string]$Base = "origin/main"
)

$ErrorActionPreference = "Stop"

Write-Host "==> Refresh publish readiness"
& pwsh ./scripts/update_publish_readiness.ps1 -Branch $Branch -Base $Base
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "==> Refresh delivery manifest"
& pwsh ./scripts/update_cleanup_delivery_manifest.ps1 -Base $Base
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Refresh completed."
exit 0
