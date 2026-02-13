param(
  [string]$OutJson = "output/autopilot/docker_compose_lint.json"
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Path (Split-Path $OutJson -Parent) -Force | Out-Null

$checks = @(
  @{ name = "main"; cmd = "docker compose -f docker-compose.yml config -q" },
  @{ name = "mcp"; cmd = "docker compose -f docker-compose.mcp.yml config -q" },
  @{ name = "base_dev"; cmd = "docker compose -f docker-compose.base.yml -f docker-compose.dev.yml config -q" },
  @{ name = "base_prod"; cmd = "docker compose -f docker-compose.base.yml -f docker-compose.prod.yml config -q" },
  @{ name = "base_autopilot"; cmd = "docker compose -f docker-compose.base.yml -f docker-compose.autopilot.yml config -q" }
)

$results = @()
foreach ($c in $checks) {
  try {
    & pwsh -NoProfile -Command $c.cmd 2>&1 | Out-Null
    $results += @{ name = $c.name; ok = $true }
  } catch {
    $results += @{ name = $c.name; ok = $false; error = $_.Exception.Message }
  }
}

$ok = (@($results | Where-Object { -not $_.ok }).Count -eq 0)
$payload = [ordered]@{
  timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
  ok = $ok
  checks = $results
}

Set-Content -LiteralPath $OutJson -Value ($payload | ConvertTo-Json -Depth 6) -Encoding utf8
Write-Output "compose_lint_json=$OutJson"
if ($ok) { exit 0 } else { exit 2 }
