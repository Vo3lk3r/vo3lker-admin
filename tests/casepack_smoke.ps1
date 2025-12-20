[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $outDir = Join-Path $root 'output\casepacks\smoke'
  if (-not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
  $cmd = "python -m src.case_pack --ssot-root 01_SYSTEM --case-id TEST-001 --out `"$outDir`""
  $proc = & python -m src.case_pack --ssot-root 01_SYSTEM --case-id TEST-001 --out $outDir
  $lines = @($proc -split "`n")
  $line = $lines | Where-Object { $_ -match '^CASEPACK_PATH=' } | Select-Object -First 1
  if (-not $line) { throw "CASEPACK_PATH not emitted" }
  $zipPath = ($line -replace '^CASEPACK_PATH=', '').Trim()
  if (-not (Test-Path -LiteralPath $zipPath)) { throw "Zip not found: $zipPath" }

  Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction SilentlyContinue | Out-Null
  $item = Get-Item -LiteralPath $zipPath
  if ($item.Length -lt 1024) { throw "Zip too small: $($item.Length) bytes" }
  $zip = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
  $entries = $zip.Entries
  if ($entries.Count -le 0) { throw "Zip has no entries" }
  $hasManifest = $entries | Where-Object { $_.FullName -match 'manifest\.json$' }
  $hasIndex = $entries | Where-Object { $_.FullName -match 'index\.md$' }
  $zip.Dispose()
  if (-not $hasManifest) { throw "manifest.json missing in zip" }
  if (-not $hasIndex) { throw "index.md missing in zip" }

  Write-Host "[SMOKE] casepack zip ok: $zipPath entries=$($entries.Count) bytes=$($item.Length)" -ForegroundColor Green
}
finally {
  Pop-Location
}
