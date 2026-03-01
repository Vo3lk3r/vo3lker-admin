param(
    [string]$Branch = "chore/cleanup-quality-gate-basis",
    [string]$Base = "origin/main"
)

$ErrorActionPreference = "Stop"

Write-Host "==> Preflight"
& pwsh ./scripts/preflight_cleanup_publish.ps1 -Branch $Branch -Base $Base
$preCode = $LASTEXITCODE
if ($preCode -ne 0) {
    Write-Host "Abbruch: Preflight nicht erfolgreich (exit=$preCode)."
    exit $preCode
}

Write-Host "==> Publish + PR"
& pwsh ./scripts/publish_cleanup_pr_when_online.ps1 -Branch $Branch -Base ($Base -replace '^origin/', '')
$pubCode = $LASTEXITCODE
if ($pubCode -ne 0) {
    Write-Host "Abbruch: Publish fehlgeschlagen (exit=$pubCode)."
    exit $pubCode
}

Write-Host "Fertig: Cleanup-Branch gepusht und PR erstellt."
exit 0
