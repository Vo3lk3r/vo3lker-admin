[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path $PSScriptRoot).Path
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$scriptPath = Join-Path $Workspace "01_CORE\observability\sync_observability.ps1"
$latestPath = Join-Path $Workspace "01_CORE\observability\data\latest.json"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing observability sync script: $scriptPath"
}

Push-Location $Workspace
try {
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -Workspace $Workspace
  $exitCode = $LASTEXITCODE
  if (Test-Path -LiteralPath $latestPath -PathType Leaf) {
    try {
      $latest = Get-Content -LiteralPath $latestPath -Raw | ConvertFrom-Json -Depth 20
      if ($null -ne $latest) {
        [pscustomobject]@{
          updated_at_utc = $latest.updated_at_utc
          last_run_id = $latest.last_run_id
          latest_report = $latest.latest_report
          latest_summary = $latest.latest_summary
        } | ConvertTo-Json -Depth 5
      }
    } catch {
      Write-Warning ("Observability sync completed, but latest pointer could not be read: {0}" -f $_.Exception.Message)
    }
  }
  exit $exitCode
} finally {
  Pop-Location
}
