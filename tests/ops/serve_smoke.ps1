Param(
  [int]$Port = 8787
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Test-PortFree {
  param([int]$Port)
  try {
    $c = New-Object System.Net.Sockets.TcpClient
    $c.Connect("127.0.0.1", $Port)
    $c.Close()
    return $false
  } catch { return $true }
}

$repoRoot    = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$serveScript = Join-Path $repoRoot "ops\serve.ps1"
if (-not (Test-Path -LiteralPath $serveScript)) { throw "serve.ps1 not found: $serveScript" }

for ($i=0; $i -lt 10; $i++) {
  if (Test-PortFree -Port $Port) { break }
  $Port++
}
if (-not (Test-PortFree -Port $Port)) { throw "No free port found." }

$cmd = Get-Command $serveScript
$hasPortParam = $cmd.Parameters.ContainsKey("Port")

$job = Start-Job -ScriptBlock {
  param($serveScript, $Port, $hasPortParam)
  if ($hasPortParam) {
    pwsh -NoProfile -ExecutionPolicy Bypass -File $serveScript -Port $Port
  } else {
    pwsh -NoProfile -ExecutionPolicy Bypass -File $serveScript
  }
} -ArgumentList $serveScript, $Port, $hasPortParam

try {
  $url = ("http://localhost:{0}/" -f $Port)
  $deadline = (Get-Date).AddSeconds(25)
  $ok = $false

  while ((Get-Date) -lt $deadline) {
    try {
      $resp = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3
      if ($resp.StatusCode -eq 200 -and ($resp.Content -match '<html|<!doctype')) {
        $ok = $true
        break
      }
    } catch {}
    Start-Sleep -Milliseconds 500
  }

  if (-not $ok) { throw "Server did not respond with 200+HTML on $url within timeout." }
  Write-Host "[OK] serve.ps1 responded with 200 and HTML on $url"
}
finally {
  Stop-Job $job -ErrorAction SilentlyContinue | Out-Null
  Remove-Job $job -Force -ErrorAction SilentlyContinue | Out-Null
}
