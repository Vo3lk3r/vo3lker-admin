param(
    [string]$OutDir = "logs\snapshots"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

$python = "..\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$paths = @(
    "governance\decision_queue.jsonl",
    "config\publish_policy.yml",
    "docs",
    "logs\status_latest.txt",
    "logs\audit.log"
)

$args = @("tools\make_snapshot.py")
foreach ($p in $paths) { $args += $p }
$args += @("--out", $OutDir)

Write-Host "VO3LK3R v1.2 Snapshot start"
Write-Host "Pack: $packRoot"
Write-Host "Python: $python"

& $python @args
exit $LASTEXITCODE
