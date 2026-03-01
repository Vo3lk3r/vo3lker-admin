param(
  [int]$Port = 8787,
  [int]$WaitSeconds = 3
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$brokerRoot = Join-Path $repoRoot "tools\automation_starter_broker"
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
$pythonExe = if (Test-Path -LiteralPath $venvPython) { $venvPython } else { "python" }

$args = @(
  '-m', 'uvicorn',
  'broker.app:app',
  '--host', '127.0.0.1',
  '--port', "$Port",
  '--log-level', 'warning'
)

$proc = $null
try {
  $proc = Start-Process -FilePath $pythonExe -ArgumentList $args -PassThru -WorkingDirectory $brokerRoot -WindowStyle Hidden
  Start-Sleep -Seconds $WaitSeconds
  $resp = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/health" -f $Port) -Method Get -TimeoutSec 5
  $ok = ($null -ne $resp.ok) -and ([bool]$resp.ok)
  [pscustomobject]@{
    ok = $ok
    pid = $proc.Id
    port = $Port
    health = $resp
  } | ConvertTo-Json -Depth 6
  if (-not $ok) { exit 2 }
}
catch {
  [pscustomobject]@{
    ok = $false
    pid = $(if ($proc) { $proc.Id } else { $null })
    port = $Port
    error = $_.Exception.Message
  } | ConvertTo-Json -Depth 6
  exit 2
}
finally {
  if ($proc -and -not $proc.HasExited) {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
  }
}
