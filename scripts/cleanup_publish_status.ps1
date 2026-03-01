param(
    [string]$Branch = "chore/cleanup-quality-gate-basis",
    [string]$Base = "origin/main"
)

$ErrorActionPreference = "Stop"

Write-Host "==> Update readiness report"
& pwsh ./scripts/update_publish_readiness.ps1 -Branch $Branch -Base $Base

Write-Host "==> Run preflight"
& pwsh ./scripts/preflight_cleanup_publish.ps1 -Branch $Branch -Base $Base
$pre = $LASTEXITCODE

$report = "reports/stability_core/PUBLISH_READINESS_2026-03-01.md"
if (Test-Path -LiteralPath $report) {
    Write-Host "==> Latest readiness snapshot"
    Get-Content -LiteralPath $report -TotalCount 20
}

if ($pre -eq 0) {
    Write-Host "GO: publish path is ready."
    exit 0
}

Write-Host "NO-GO: fix auth/network checks first."
exit $pre
