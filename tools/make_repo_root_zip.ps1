[CmdletBinding()]
param(
  [string]$OutDir = "exports",
  [string]$Prefix = "VO3LK3R_STATEPACK"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$outAbs = [System.IO.Path]::GetFullPath((Join-Path $root $OutDir))

if (-not $outAbs.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Refusing OutDir outside repo root: $OutDir"
}

$reportsRoot = [System.IO.Path]::GetFullPath((Join-Path $root "reports"))
$allowReportsOutDir = ($env:VO3LK3R_ALLOW_REPORTS_OUTDIR -eq "1")
if (($outAbs -eq $reportsRoot -or $outAbs.StartsWith(($reportsRoot + [System.IO.Path]::DirectorySeparatorChar), [System.StringComparison]::OrdinalIgnoreCase)) -and -not $allowReportsOutDir) {
  throw "Refusing OutDir under reports/ to prevent recursive artifact growth: $OutDir (set VO3LK3R_ALLOW_REPORTS_OUTDIR=1 to override intentionally)"
}

New-Item -ItemType Directory -Force -Path $outAbs | Out-Null

$ts = (Get-Date -Format "yyyyMMdd_HHmmss")
$zipPath = Join-Path $outAbs ("{0}_{1}.zip" -f $Prefix, $ts)

if (Test-Path -LiteralPath $zipPath) {
  Remove-Item -LiteralPath $zipPath -Force
}

# Minimal statepack: create a small package to keep verify fast.
$tmp = Join-Path $outAbs "_statepack_tmp"
if (Test-Path -LiteralPath $tmp) {
  Remove-Item -LiteralPath $tmp -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

$info = @(
  "STATEPACK_SHIM=1"
  ("ROOT={0}" -f $root)
  ("UTC={0:o}" -f ([DateTime]::UtcNow))
)
$info | Set-Content -LiteralPath (Join-Path $tmp "STATEPACK_INFO.txt") -Encoding UTF8

foreach ($name in @("README.md", "VERSION.txt", "requirements.txt")) {
  $src = Join-Path $root $name
  if (Test-Path -LiteralPath $src) {
    Copy-Item -LiteralPath $src -Destination (Join-Path $tmp $name) -Force
  }
}

Compress-Archive -Force -Path (Join-Path $tmp "*") -DestinationPath $zipPath
Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "STATEPACK_PATH=$zipPath"
