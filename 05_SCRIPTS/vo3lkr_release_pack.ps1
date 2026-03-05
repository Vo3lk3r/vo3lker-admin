param(
  [string]$ConfigPath = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$builder = Join-Path $root "01_CORE\release\release_pack_builder.py"
$defaultConfig = Join-Path $root "01_CORE\release\release_config.json"

if (-not (Test-Path $builder -PathType Leaf)) {
  throw "release_pack_builder.py not found: $builder"
}

if ([string]::IsNullOrWhiteSpace($ConfigPath)) {
  $ConfigPath = $defaultConfig
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
$output = python $builder --config $ConfigPath
$rc = $LASTEXITCODE
if ($rc -ne 0) {
  throw "Release pack builder failed with exit code $rc"
}

Write-Output $output
try {
  $parsed = $output | ConvertFrom-Json
  if ($parsed.zip_path) {
    Write-Host "Release pack created: $($parsed.zip_path)"
  }
} catch {
  Write-Host "Release pack created."
}
