[CmdletBinding()]
param(
  [string]$OutDir = 'exports',
  [string]$Prefix = 'repo_root',
  [switch]$IncludeShortSha = $true,
  [string[]]$ExcludeRepoPaths = @('output', 'out', 'backup', '.venv', '__pycache__')
)

$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$stamp = Get-Date -Format 'yyyy-MM-dd_HHmmss'

$outDirAbs = (Join-Path $repoRoot $OutDir)
New-Item -ItemType Directory -Path $outDirAbs -Force | Out-Null

$shortSha = ''
if ($IncludeShortSha) {
  try {
    $shortSha = (& git -C $repoRoot rev-parse --short HEAD 2>$null)
    if ($LASTEXITCODE -ne 0) { $shortSha = '' }
    $shortSha = ($shortSha ?? '').Trim()
  }
  catch {
    $shortSha = ''
  }
}

$fileName = if ($shortSha) {
  "{0}_{1}__{2}.zip" -f $Prefix, $stamp, $shortSha
}
else {
  "{0}_{1}.zip" -f $Prefix, $stamp
}

$zipPath = Join-Path $outDirAbs $fileName
if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }

# Tracked-only statepack: uses git archive so untracked/build artifacts are excluded by default.
# Also excludes known generated folders even if they are (accidentally) tracked.
$archiveArgs = @(
  'archive',
  '--format=zip',
  '--output',
  $zipPath,
  'HEAD',
  '--',
  '.'
)

foreach ($p in $ExcludeRepoPaths) {
  if ($p -and $p.Trim()) {
    $archiveArgs += ":(exclude)$($p.Trim())"
  }
}

& git -C $repoRoot @archiveArgs
if ($LASTEXITCODE -ne 0) {
  throw "git archive failed (exit code $LASTEXITCODE). Ensure this is a git repo and git is installed."
}

if (-not (Test-Path -LiteralPath $zipPath)) {
  throw "Statepack zip not found after creation: $zipPath"
}

$item = Get-Item -LiteralPath $zipPath
if ($item.Length -le 0) {
  Remove-Item -LiteralPath $zipPath -Force -ErrorAction SilentlyContinue
  throw "Statepack zip is empty: $zipPath"
}

Write-Host "[OK] ZIP created: $($item.FullName)" -ForegroundColor Green
Write-Host "[OK] Size: $([Math]::Round($item.Length/1MB,2)) MB ($($item.Length) bytes)" -ForegroundColor Green
