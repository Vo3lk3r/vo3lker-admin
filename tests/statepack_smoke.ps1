[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $root 'tools\make_repo_root_zip.ps1'
if (-not (Test-Path -LiteralPath $scriptPath)) {
  throw "make_repo_root_zip.ps1 not found at $scriptPath"
}

$tempOutRel = "tmp_statepack_smoke_$([Guid]::NewGuid().ToString('N').Substring(0,8))"
$tempDir = New-Item -ItemType Directory -Path (Join-Path $root $tempOutRel) -Force
try {
  Push-Location $root
  $zipPath = (& pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -OutDir $tempOutRel -Prefix 'STATEPACK_SMOKE' -MinBytes 1024 | Select-Object -Last 1)
  if ($zipPath) { $zipPath = $zipPath.Trim() }
  if (-not $zipPath) { throw "No path returned from make_repo_root_zip.ps1" }
  if (-not (Test-Path -LiteralPath $zipPath)) { throw "Zip not found: $zipPath" }

  $item = Get-Item -LiteralPath $zipPath
  if ($item.Length -lt 1024) { throw "Zip too small: $($item.Length) bytes" }

  Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction SilentlyContinue | Out-Null
  $zip = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
  $entryCount = $zip.Entries.Count
  $zip.Dispose()

  if ($entryCount -le 0) { throw "Zip contains no entries: $zipPath" }

  Write-Host "[SMOKE] statepack zip ok: $zipPath entries=$entryCount bytes=$($item.Length)" -ForegroundColor Green
}
finally {
  Pop-Location
  if (Test-Path -LiteralPath $tempDir) {
    Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
  }
}
