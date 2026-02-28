param(
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$targets = @(
    "REVENUE_OFF",
    "REVENUE_LOCK",
    "REVENUE_APPROVED"
)

$removed = @()
$kept = @()

foreach ($name in $targets) {
    $path = Join-Path $repoRoot $name
    if (Test-Path $path) {
        if ($DryRun) {
            $kept += "$name (würde entfernt)"
        } else {
            Remove-Item $path -Force -ErrorAction Stop
            $removed += $name
        }
    } else {
        $kept += "$name (nicht vorhanden)"
    }
}

if ($DryRun) {
    Write-Host "DryRun aktiv. Keine Dateien gelöscht."
} else {
    Write-Host "Defaults wiederhergestellt."
}

if ($removed.Count -gt 0) {
    Write-Host "Entfernt:"
    foreach ($item in $removed) { Write-Host "- $item" }
}

if ($kept.Count -gt 0) {
    Write-Host "Status:"
    foreach ($item in $kept) { Write-Host "- $item" }
}

Write-Host "Nächste Schritte:"
Write-Host "1) Systemstatus neu erzeugen: pwsh -File .\\tools\\revenue_system_status.ps1"
Write-Host "2) Optional All-in-One Lauf starten"
