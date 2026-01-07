<#
.SYNOPSIS
Fix missing CONNECTOR_CONFIG.template.json by copying from existing config.

.DESCRIPTION
Creates CONNECTOR_CONFIG.template.json from the existing CONNECTOR_CONFIG.json
if the template is missing. This resolves the doctor warning about missing template.
#>

[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$RepoRoot = Split-Path -Parent $PSScriptRoot
$baseDir = Join-Path $RepoRoot '01_SYSTEM\base'
$configReal = Join-Path $baseDir 'CONNECTOR_CONFIG.json'
$configTemplate = Join-Path $baseDir 'CONNECTOR_CONFIG.template.json'

Write-Host "==> Fixing connector template" -ForegroundColor Cyan
Write-Host ""

if (Test-Path -LiteralPath $configTemplate) {
  Write-Host "[OK] Template already exists: $configTemplate" -ForegroundColor Green
  exit 0
}

if (-not (Test-Path -LiteralPath $configReal)) {
  Write-Host "[ERROR] Source config not found: $configReal" -ForegroundColor Red
  Write-Host "Cannot create template without source." -ForegroundColor Yellow
  exit 1
}

try {
  Copy-Item -LiteralPath $configReal -Destination $configTemplate -Force
  Write-Host "[OK] Created template from existing config" -ForegroundColor Green
  Write-Host "     Template: $configTemplate" -ForegroundColor Gray
  Write-Host ""
  Write-Host "Verify with: pwsh .\vo3lkr.ps1 doctor" -ForegroundColor Cyan
  exit 0
}
catch {
  Write-Host "[ERROR] Failed to create template: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
