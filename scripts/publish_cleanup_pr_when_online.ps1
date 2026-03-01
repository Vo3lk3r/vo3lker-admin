param(
    [string]$Branch = "chore/cleanup-quality-gate-basis",
    [string]$Base = "main",
    [string]$Title = "chore: cleanup baseline with quality-gate/governance foundation",
    [string]$BodyFile = "docs/runbooks/PR_DRAFT_CLEANUP_QUALITY_GATE_BASIS.md"
)

$ErrorActionPreference = "Stop"

function Ensure-Tool {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Tool fehlt: $Name"
    }
}

Ensure-Tool git
Ensure-Tool gh

$current = (& git branch --show-current).Trim()
if ($current -ne $Branch) {
    throw "Falscher Branch. Aktuell: '$current', erwartet: '$Branch'"
}

Write-Host "==> Push branch $Branch"
& git push -u origin $Branch
if ($LASTEXITCODE -ne 0) {
    throw "Push fehlgeschlagen."
}

if (-not (Test-Path -LiteralPath $BodyFile)) {
    throw "PR Body nicht gefunden: $BodyFile"
}

Write-Host "==> Create PR against $Base"
& gh pr create --base $Base --head $Branch --title $Title --body-file $BodyFile
if ($LASTEXITCODE -ne 0) {
    throw "PR-Erstellung fehlgeschlagen."
}

Write-Host "Fertig: Branch gepusht und PR erstellt."
