param(
    [string]$MirrorPath = "C:\Users\volke\Desktop\Info für GPT",
    [switch]$NoMirror
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

Write-Host "[all-in-one] Schritt 1/3: Fallback SAFE-Lauf starten..."
if ($NoMirror) {
    pwsh -File .\tools\revenue_manual_fallback.ps1 -NoMirror | Out-Host
} else {
    pwsh -File .\tools\revenue_manual_fallback.ps1 | Out-Host
}

Write-Host "[all-in-one] Schritt 2/3: Daily Bundle erzeugen..."
if ($NoMirror) {
    pwsh -File .\tools\revenue_daily_bundle.ps1 -NoMirror | Out-Host
} else {
    pwsh -File .\tools\revenue_daily_bundle.ps1 -MirrorPath $MirrorPath | Out-Host
}

Write-Host "[all-in-one] Schritt 3/3: System-Status erzeugen..."
pwsh -File .\tools\revenue_system_status.ps1 | Out-Host

Write-Host "[all-in-one] Fertig."
Write-Host "Nächste Schritte:"
Write-Host "1) System-Status lesen"
Write-Host "2) Morning/Evening/Handover prüfen"
Write-Host "3) Offene Due-Diligence und Reviews schließen"
