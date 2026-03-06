[CmdletBinding()]
param(
  [int]$WarnDiskFreeGB = 100,
  [double]$WarnMemoryAvailableGB = 4.0,
  [int]$LogRetentionDays = 30,
  [string[]]$IgnoreWarnChecks = @()
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Resolve-WorkspaceRoot {
  $candidates = New-Object System.Collections.Generic.List[string]
  if (-not [string]::IsNullOrWhiteSpace($env:VO3LKR_ROOT)) {
    $candidates.Add($env:VO3LKR_ROOT) | Out-Null
  }
  $candidates.Add($PSScriptRoot) | Out-Null
  if (([string]$PSScriptRoot) -match '\\\.codex\\\.sandbox\\cwd\\' -and (Test-Path -LiteralPath "C:\Users\volke\Vo3lk3r\tools\healthcheck" -PathType Container)) {
    $candidates.Add("C:\Users\volke\Vo3lk3r") | Out-Null
  }

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    try {
      $resolved = (Resolve-Path -LiteralPath $candidate -ErrorAction Stop).Path
      if (Test-Path -LiteralPath (Join-Path $resolved "tools\healthcheck") -PathType Container) {
        return $resolved
      }
    } catch {
      continue
    }
  }

  throw "Workspace root could not be resolved."
}

$workspace = Resolve-WorkspaceRoot
$scriptPath = Join-Path $workspace "tools\healthcheck\healthcheck.ps1"
if (-not (Test-Path -LiteralPath $scriptPath)) { throw "Missing script: $scriptPath" }
# Safe wrapper: no deletes, UTC reporting in downstream artifacts, no overwrite of existing single-file reports
& $scriptPath -Workspace $workspace -WarnDiskFreeGB $WarnDiskFreeGB -WarnMemoryAvailableGB $WarnMemoryAvailableGB -LogRetentionDays $LogRetentionDays -IgnoreWarnChecks $IgnoreWarnChecks
exit $LASTEXITCODE
