param(
  [string]$EnvPath = "C:\Users\volke\Vo3lk3r\01_SYSTEM\SECRETS\clean\.env",
  [string[]]$Keys = @(
    "GITHUB_TOKEN",
    "OPENAI_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID"
  ),
  [switch]$Json
)

$ErrorActionPreference = "Stop"

if (!(Test-Path -LiteralPath $EnvPath)) {
  throw "Missing .env file: $EnvPath"
}

$loaded = @()
$lines = Get-Content -LiteralPath $EnvPath
foreach ($line in $lines) {
  if ($line -match '^\s*#' -or $line -notmatch '=') {
    continue
  }

  $parts = $line.Split('=', 2)
  $key = $parts[0].Trim()
  if ($Keys -notcontains $key) {
    continue
  }

  $value = $parts[1].Trim()
  [Environment]::SetEnvironmentVariable($key, $value, "Process")
  $loaded += [PSCustomObject]@{
    name = $key
    loaded = -not [string]::IsNullOrWhiteSpace($value)
    length = if ($value) { $value.Length } else { 0 }
  }
}

$payload = [PSCustomObject]@{
  env_path = $EnvPath
  loaded_count = @($loaded | Where-Object { $_.loaded }).Count
  requested_count = $Keys.Count
  keys = $loaded
}

if ($Json) {
  $payload | ConvertTo-Json -Depth 5
  exit 0
}

Write-Host "Loaded $($payload.loaded_count)/$($payload.requested_count) keys into the current process."
Write-Host "Use dot-sourcing to keep them in your shell:"
Write-Host ". .\\run_load_secret_env.ps1"
