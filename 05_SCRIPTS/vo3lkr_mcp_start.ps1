param(
  [switch]$StartProcesses,
  [switch]$AllowNetwork
)

$ErrorActionPreference = "Stop"
$root = "C:\Users\volke\Vo3lk3r"
$mcpDir = Join-Path $root "01_CORE\mcp"
$logDir = Join-Path $mcpDir "logs"
$registryFile = Join-Path $mcpDir "mcp_registry.json"
$healthcheck = Join-Path $mcpDir "mcp_healthcheck.py"

New-Item -ItemType Directory -Force $logDir | Out-Null

if (-not (Test-Path $registryFile)) {
  throw "Missing registry: $registryFile"
}

$registry = Get-Content -Raw $registryFile | ConvertFrom-Json
$started = @()
$skipped = @()

foreach ($server in $registry.servers) {
  if ($server.status -ne "enabled") { continue }

  $name = [string]$server.name
  $networkRequired = [bool]$server.network_required
  $pidFile = Join-Path $logDir ("{0}.pid" -f $name)

  if ($networkRequired -and -not $AllowNetwork.IsPresent) {
    $skipped += "$name (network disabled)"
    continue
  }

  if (-not $StartProcesses.IsPresent) {
    $skipped += "$name (dry-run)"
    continue
  }

  $cmd = @()
  foreach ($part in $server.command) {
    $cmd += [string]$part
  }

  if ($cmd.Count -lt 1) {
    $skipped += "$name (missing command)"
    continue
  }

  $exe = $cmd[0]
  $args = @()
  if ($cmd.Count -gt 1) {
    $args = $cmd[1..($cmd.Count - 1)]
  }

  try {
    $outLog = Join-Path $logDir ("{0}.out.log" -f $name)
    $errLog = Join-Path $logDir ("{0}.err.log" -f $name)
    $proc = Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory $root -RedirectStandardOutput $outLog -RedirectStandardError $errLog -WindowStyle Hidden -PassThru
    Set-Content -Path $pidFile -Value $proc.Id -Encoding ascii
    $started += "$name (pid=$($proc.Id))"
  }
  catch {
    $skipped += "$name (start failed: $($_.Exception.Message))"
  }
}

python $healthcheck --write-status | Out-Null

Write-Host "MCP start complete"
Write-Host "Started:" ($started -join ", ")
Write-Host "Skipped:" ($skipped -join ", ")
Write-Host "Status file: $logDir\mcp_status.json"
