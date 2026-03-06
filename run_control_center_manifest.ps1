[CmdletBinding()]
param(
  [string]$Workspace = ""
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Resolve-WorkspaceRoot {
  param([string]$RequestedRoot)

  $candidates = New-Object System.Collections.Generic.List[string]
  if (-not [string]::IsNullOrWhiteSpace($RequestedRoot)) {
    $candidates.Add($RequestedRoot) | Out-Null
  }
  if (-not [string]::IsNullOrWhiteSpace($env:VO3LKR_ROOT)) {
    $candidates.Add($env:VO3LKR_ROOT) | Out-Null
  }
  $candidates.Add($PSScriptRoot) | Out-Null
  if (([string]$PSScriptRoot) -match '\\\.codex\\\.sandbox\\cwd\\' -and (Test-Path -LiteralPath "C:\Users\volke\Vo3lk3r\01_CORE" -PathType Container)) {
    $candidates.Add("C:\Users\volke\Vo3lk3r") | Out-Null
  }

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    try {
      $resolved = (Resolve-Path -LiteralPath $candidate -ErrorAction Stop).Path
      if (Test-Path -LiteralPath (Join-Path $resolved "01_CORE") -PathType Container) {
        return $resolved
      }
    } catch {
      continue
    }
  }

  throw "Workspace root could not be resolved."
}

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return $null
  }
  try {
    return Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -Depth 50
  } catch {
    return $null
  }
}

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 20)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$manifestPath = Join-Path $Workspace "01_CORE\control_center\control_center_manifest.json"
$outPath = Join-Path $Workspace "01_CORE\dev_agent\data\control_center_manifest_latest.json"
$manifest = Read-JsonFile -Path $manifestPath
if (-not $manifest) {
  throw "Missing or invalid manifest: $manifestPath"
}

$checks = New-Object System.Collections.Generic.List[object]

$serverPath = Join-Path $Workspace $manifest.primary_server.path
$checks.Add([pscustomobject]@{
  name = "primary_server"
  path = $manifest.primary_server.path
  exists = (Test-Path -LiteralPath $serverPath -PathType Leaf)
}) | Out-Null

foreach ($path in @($manifest.api_modules)) {
  $checks.Add([pscustomobject]@{
    name = "api_module"
    path = $path
    exists = (Test-Path -LiteralPath (Join-Path $Workspace $path) -PathType Leaf)
  }) | Out-Null
}

foreach ($path in @($manifest.runtime_ops)) {
  $checks.Add([pscustomobject]@{
    name = "runtime_op"
    path = $path
    exists = (Test-Path -LiteralPath (Join-Path $Workspace $path) -PathType Leaf)
  }) | Out-Null
}

foreach ($name in @($manifest.foundation_integration.PSObject.Properties.Name)) {
  $relativePath = [string]$manifest.foundation_integration.$name
  $checks.Add([pscustomobject]@{
    name = "integration:$name"
    path = $relativePath
    exists = (Test-Path -LiteralPath (Join-Path $Workspace $relativePath))
  }) | Out-Null
}

$overallStatus = if (@($checks | Where-Object { -not $_.exists }).Count -gt 0) { "warn" } else { "ok" }
$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  manifest = $manifestPath
  component = $manifest.component
  port = $manifest.primary_server.port
  overall_status = $overallStatus
  checks = $checks
}

Write-JsonFile -Path $outPath -Payload $payload -Depth 20
$payload | ConvertTo-Json -Depth 20
if ($overallStatus -eq "warn") { exit 1 }
exit 0
