param(
    [string]$OutFile = "logs\ops_status_line.txt",
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$line = ""
try {
    $line = & (Join-Path $PSScriptRoot "print_ops_summary.ps1")
    if ($LASTEXITCODE -eq $null) { $LASTEXITCODE = 0 }
} catch {
    $line = "[OPS] FEHLER | print_ops_summary Aufruf fehlgeschlagen"
}

if (-not $line) {
    $line = "[OPS] FEHLER | keine Ausgabe"
}

Set-Content -Encoding UTF8 -Path $OutFile -Value $line
if (-not $Quiet) {
    Write-Host "OPS-Statuszeile geschrieben: $OutFile"
}
exit 0
