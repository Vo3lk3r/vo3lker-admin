param(
  [switch]$Force
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$gitDir = Join-Path $repoRoot ".git"
if (!(Test-Path -LiteralPath $gitDir)) { throw ".git not found at $gitDir" }

$hooksDir = Join-Path $gitDir "hooks"
New-Item -ItemType Directory -Force -Path $hooksDir | Out-Null
$hookPath = Join-Path $hooksDir "pre-commit"
$scanScript = Join-Path $repoRoot "tools\security\secrets_audit\precommit_staged_scan.ps1"
if (!(Test-Path -LiteralPath $scanScript)) { throw "Scan script missing: $scanScript" }

if ((Test-Path -LiteralPath $hookPath) -and -not $Force) {
  throw "pre-commit hook already exists. Use -Force to overwrite."
}

$hookContent = @"
#!/bin/sh
pwsh -NoProfile -ExecutionPolicy Bypass -File "$scanScript"
exit `$?
"@

Set-Content -LiteralPath $hookPath -Value $hookContent -Encoding UTF8
Write-Host "Installed direct git pre-commit hook:"
Write-Host $hookPath
Write-Host "Hook target:"
Write-Host $scanScript
