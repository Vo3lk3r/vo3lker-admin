param(
    [string]$StatusFile = "logs\status_latest.txt"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

$python = "..\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$result = & $python "tools\one_line_status.py" 2>&1
$exitCode = $LASTEXITCODE

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), ($result -join " ")
$line | Set-Content -Encoding UTF8 -Path $StatusFile

Write-Host $line
exit $exitCode
