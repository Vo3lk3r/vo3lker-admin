param(
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"

function Set-EnvFromFile {
  param([Parameter(Mandatory = $true)][string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) { return }

  Get-Content -LiteralPath $Path -ErrorAction Stop | ForEach-Object {
    $line = $_.Trim()
    if ([string]::IsNullOrWhiteSpace($line)) { return }
    if ($line.StartsWith("#")) { return }
    $idx = $line.IndexOf("=")
    if ($idx -lt 1) { return }
    $key = $line.Substring(0, $idx).Trim()
    $value = $line.Substring($idx + 1).Trim()
    if ([string]::IsNullOrWhiteSpace($key)) { return }
    if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($key, "Process"))) {
      [Environment]::SetEnvironmentVariable($key, $value, "Process")
    }
  }
}

$kernel = Join-Path $RepoRoot "config\.env"
$local = Join-Path $RepoRoot "config\.env.local"

# Load order: kernel -> local, existing process variables always win.
Set-EnvFromFile -Path $kernel
Set-EnvFromFile -Path $local
