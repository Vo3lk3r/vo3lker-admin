$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$path = Join-Path $repoRoot "docs\revenue_engine\COMMANDS_DE.md"
if (-not (Test-Path $path)) {
    throw "Datei fehlt: $path"
}

Get-Content -Encoding UTF8 $path | Out-Host
Write-Host ""
Write-Host "Nächste Schritte:"
Write-Host "1) Einen Block auswählen und direkt ausführen"
Write-Host "2) Bei Unsicherheit: revenue_all_in_one.ps1 -NoMirror"
