param(
  [string]$PathToCheck = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

# English comment: enforce execution only inside the VO3LK3R sandbox root.
$SandboxRoot = "C:\Users\volke\Vo3lk3r"
$LogFile = Join-Path $SandboxRoot "01_CORE\monitoring\logs\guardian_hardening.log"

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogFile) | Out-Null

try {
  $resolvedRoot = [System.IO.Path]::GetFullPath($SandboxRoot).TrimEnd('\')
  $resolvedPath = [System.IO.Path]::GetFullPath($PathToCheck).TrimEnd('\')
  $inside = ($resolvedPath.Equals($resolvedRoot, [System.StringComparison]::OrdinalIgnoreCase)) -or
    ($resolvedPath.StartsWith($resolvedRoot + "\", [System.StringComparison]::OrdinalIgnoreCase))

  $entry = @{
    time = (Get-Date).ToUniversalTime().ToString("o")
    event = "enforce_scope"
    path = $resolvedPath
    sandbox_root = $resolvedRoot
    allowed = $inside
    reason = if ($inside) { "inside_sandbox" } else { "outside_sandbox" }
  } | ConvertTo-Json -Compress
  Add-Content -Path $LogFile -Value $entry -Encoding utf8

  if (-not $inside) {
    Write-Error "Blocked: script execution path is outside sandbox root."
    exit 1
  }

  Write-Output "SCOPE CHECK: PASS"
  exit 0
}
catch {
  $entry = @{
    time = (Get-Date).ToUniversalTime().ToString("o")
    event = "enforce_scope_error"
    path = $PathToCheck
    allowed = $false
    reason = $_.Exception.Message
  } | ConvertTo-Json -Compress
  Add-Content -Path $LogFile -Value $entry -Encoding utf8
  throw
}
