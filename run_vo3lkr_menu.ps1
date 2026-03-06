[CmdletBinding()]
param(
  [string]$Workspace = "",
  [switch]$SmokeTest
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
  if (([string]$PSScriptRoot) -match '\\\.codex\\\.sandbox\\cwd\\' -and (Test-Path -LiteralPath "C:\Users\volke\Vo3lk3r\01_CORE\ops" -PathType Container)) {
    $candidates.Add("C:\Users\volke\Vo3lk3r") | Out-Null
  }

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    try {
      $resolved = (Resolve-Path -LiteralPath $candidate -ErrorAction Stop).Path
      if (Test-Path -LiteralPath (Join-Path $resolved "01_CORE\ops\vo3lkr.ps1") -PathType Leaf) {
        return $resolved
      }
    } catch {
      continue
    }
  }

  throw "Workspace root could not be resolved."
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$scriptPath = Join-Path $Workspace "01_CORE\ops\vo3lkr.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing script: $scriptPath"
}

Push-Location $Workspace
try {
  if ($SmokeTest) {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -SmokeTest
  } else {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath
  }
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
