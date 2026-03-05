param(
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$RecoveryScript = Join-Path $Root "01_CORE\recovery\auto_recovery.py"
$ConfigFile = Join-Path $Root "01_CORE\recovery\recovery_config.json"

if (-not (Test-Path $RecoveryScript)) {
  throw "Recovery script nicht gefunden: $RecoveryScript"
}
if (-not (Test-Path $ConfigFile)) {
  throw "Recovery config nicht gefunden: $ConfigFile"
}

$PythonExe = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
  $PythonExe = "python"
}

$args = @($RecoveryScript, "--config", $ConfigFile)
if ($Once) {
  $args += "--once"
}

Push-Location $Root
try {
  & $PythonExe @args
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
