param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$Engine = Join-Path $Root "01_CORE\doctor\doctor_engine.py"

if (-not (Test-Path $Engine)) {
  Write-Error "Doctor engine not found: $Engine"
  exit 1
}

$DoctorDir = Join-Path $Root "01_CORE\doctor"
$LogFile = Join-Path $Root "01_CORE\monitoring\logs\doctor.log"
New-Item -ItemType Directory -Force -Path $DoctorDir | Out-Null
if (-not (Test-Path $LogFile)) {
  New-Item -ItemType File -Path $LogFile | Out-Null
}

$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (Test-Path $venvPy) {
  $pythonCmd = @($venvPy)
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
  $pythonCmd = @("py", "-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
  $pythonCmd = @("python")
} else {
  Write-Error "No Python runtime found (.venv, py, python)."
  exit 1
}

Push-Location $Root
try {
  if ($pythonCmd.Length -gt 1) {
    $extra = $pythonCmd[1..($pythonCmd.Length - 1)]
    & $pythonCmd[0] @extra $Engine
  } else {
    & $pythonCmd[0] $Engine
  }

  if ($LASTEXITCODE -ne 0) {
    Write-Error "Doctor run failed with exit code $LASTEXITCODE."
    exit 1
  }

  Write-Output "doctor_report.json -> $Root\\01_CORE\\doctor\\doctor_report.json"
  Write-Output "doctor_report.md   -> $Root\\01_CORE\\doctor\\doctor_report.md"
  exit 0
} finally {
  Pop-Location
}
