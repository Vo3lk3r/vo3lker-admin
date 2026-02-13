param(
  [string]$OutJson = "output/autopilot/docker_desktop_doctor.json",
  [string]$OutMd = "output/autopilot/docker_desktop_doctor.md",
  [switch]$IncludeComposePs
)

$ErrorActionPreference = "Stop"

function Invoke-Cmd {
  param([string]$Command)
  try {
    $output = & pwsh -NoProfile -Command $Command 2>&1
    return @{ ok = $true; output = ($output -join "`n").Trim() }
  } catch {
    return @{ ok = $false; output = $_.Exception.Message }
  }
}

$repo = (Resolve-Path ".").Path
New-Item -ItemType Directory -Path (Split-Path $OutJson -Parent) -Force | Out-Null

$checks = @()
$checks += @{ name = "docker_version"; result = (Invoke-Cmd "docker --version") }
$checks += @{ name = "docker_compose_version"; result = (Invoke-Cmd "docker compose version") }
$checks += @{ name = "docker_context"; result = (Invoke-Cmd "docker context ls") }
$checks += @{ name = "docker_info"; result = (Invoke-Cmd "docker info --format '{{json .ServerVersion}}'") }
$checks += @{ name = "compose_main_config"; result = (Invoke-Cmd "docker compose -f docker-compose.yml config -q") }
$checks += @{ name = "compose_mcp_config"; result = (Invoke-Cmd "docker compose -f docker-compose.mcp.yml config -q") }
$checks += @{ name = "compose_base_dev_config"; result = (Invoke-Cmd "docker compose -f docker-compose.base.yml -f docker-compose.dev.yml config -q") }
$checks += @{ name = "compose_base_prod_config"; result = (Invoke-Cmd "docker compose -f docker-compose.base.yml -f docker-compose.prod.yml config -q") }
$checks += @{ name = "compose_base_autopilot_config"; result = (Invoke-Cmd "docker compose -f docker-compose.base.yml -f docker-compose.autopilot.yml config -q") }
$checks += @{ name = "docker_ps"; result = (Invoke-Cmd "docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'") }
$checks += @{ name = "docker_system_df"; result = (Invoke-Cmd "docker system df") }

if ($IncludeComposePs) {
  $checks += @{ name = "compose_ps"; result = (Invoke-Cmd "docker compose -f docker-compose.yml ps") }
}

$failed = @($checks | Where-Object { -not $_.result.ok })
$payload = [ordered]@{
  timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
  repo = $repo
  ok = ($failed.Count -eq 0)
  failed_checks = @($failed | ForEach-Object { $_.name })
  checks = $checks
}

$json = $payload | ConvertTo-Json -Depth 8
Set-Content -LiteralPath $OutJson -Value $json -Encoding utf8

$lines = @(
  "# Docker Desktop Doctor"
  ""
  "- ok: $($payload.ok)"
  "- failed_checks: $((@($payload.failed_checks) -join ', '))"
  "- timestamp_utc: $($payload.timestamp_utc)"
  ""
  "## Checks"
)
foreach ($c in $checks) {
  $status = if ($c.result.ok) { "ok" } else { "fail" }
  $lines += "- $($c.name): $status"
}
Set-Content -LiteralPath $OutMd -Value ($lines -join "`n") -Encoding utf8

Write-Output "doctor_json=$OutJson"
Write-Output "doctor_md=$OutMd"
if ($payload.ok) { exit 0 } else { exit 2 }
