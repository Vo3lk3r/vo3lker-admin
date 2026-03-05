param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$apiScript = Join-Path $root "01_CORE\agent_factory\api\agent_factory_api.py"
$portFile = Join-Path $root "01_CORE\agent_factory\port.txt"

if (-not (Test-Path $apiScript -PathType Leaf)) {
  throw "agent_factory_api.py not found: $apiScript"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
$proc = Start-Process -FilePath "python" -ArgumentList @($apiScript) -WorkingDirectory $root -PassThru -WindowStyle Hidden

Start-Sleep -Milliseconds 900
$port = if (Test-Path $portFile) { (Get-Content -Raw $portFile).Trim() } else { "8793" }

Write-Output ("Agent Factory API started (PID {0})" -f $proc.Id)
Write-Output ("URL: http://127.0.0.1:{0}" -f $port)
