param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$Engine = Join-Path $Root "01_CORE\system_map\system_map_engine.py"
$OutJson = Join-Path $Root "01_CORE\system_map\out\SYSTEM_MAP.json"
$OutMd = Join-Path $Root "01_CORE\system_map\out\SYSTEM_MAP.md"
$OutMmd = Join-Path $Root "01_CORE\system_map\out\SYSTEM_MAP.mmd"

if (-not (Test-Path $Engine)) {
  Write-Error "System map engine not found: $Engine"
  exit 1
}

New-Item -ItemType Directory -Force -Path (Join-Path $Root "01_CORE\system_map\out") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Root "01_CORE\system_map\templates") | Out-Null

$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
$pythonCmd = @()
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
    Write-Error "System map generation failed with exit code $LASTEXITCODE."
    exit 1
  }

  Write-Output "SYSTEM_MAP.json -> $OutJson"
  Write-Output "SYSTEM_MAP.md   -> $OutMd"
  Write-Output "SYSTEM_MAP.mmd  -> $OutMmd"
  exit 0
} finally {
  Pop-Location
}
