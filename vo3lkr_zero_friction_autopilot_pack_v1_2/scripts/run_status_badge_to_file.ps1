param(
    [string]$OutFile = "logs\status_badge_latest.txt"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$badgeScript = Join-Path $PSScriptRoot "print_status_badge.ps1"
if (-not (Test-Path $badgeScript)) {
    "[STATUS] $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') | UNKNOWN | print_status_badge.ps1 fehlt" | Set-Content -Encoding UTF8 -Path $OutFile
    Write-Host "Badge-Datei geschrieben: $OutFile"
    exit 3
}

$line = & $badgeScript 2>&1 | Out-String
$line = $line.Trim()
if ([string]::IsNullOrWhiteSpace($line)) {
    $line = "[STATUS] $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') | UNKNOWN | Keine Ausgabe"
}

$line | Set-Content -Encoding UTF8 -Path $OutFile
Write-Host "Badge-Datei geschrieben: $OutFile"
exit $LASTEXITCODE
