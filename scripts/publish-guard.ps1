param(
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "load-env.ps1") -RepoRoot $RepoRoot

$guard = ($env:PUBLISH_GUARD | ForEach-Object { $_.Trim().ToUpperInvariant() })
$allow = ($env:ALLOW_PUBLIC_PUBLISH | ForEach-Object { $_.Trim().ToUpperInvariant() })

if ($guard -eq "ON" -and $allow -ne "ON") {
  Write-Host "Publish Guard: BLOCKED (PUBLISH_GUARD=ON, ALLOW_PUBLIC_PUBLISH!=ON)"
  exit 9
}

Write-Host "Publish Guard: PASS"
exit 0
