[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $out = & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\generate_letter.ps1 -CaseId 'TEST-001'
  $line = @($out -split "`n") | Where-Object { $_ -match '^LETTER_PATH=' } | Select-Object -First 1
  if (-not $line) { throw "LETTER_PATH not emitted" }
  $path = ($line -replace '^LETTER_PATH=','').Trim()
  if (-not (Test-Path -LiteralPath $path)) { throw "Letter not found: $path" }
  $content = Get-Content -LiteralPath $path -Raw
  if ($content -notmatch 'Betreff:') { throw "Betreff fehlt im Schreiben" }
  if ($content -notmatch 'Datum:') { throw "Datum fehlt im Schreiben" }
  if ($content -notmatch 'Anlagen') { throw "Anlagenblock fehlt im Schreiben" }
  Write-Host "[SMOKE] letter ok: $path" -ForegroundColor Green
}
finally {
  Pop-Location
}
