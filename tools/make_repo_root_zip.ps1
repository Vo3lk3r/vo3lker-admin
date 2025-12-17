[CmdletBinding()]
param(
  [string]$OutDir = 'backup',
  [string]$Prefix = 'repo_root',
  [string[]]$ExcludeFolderNames = @('.git', '.venv', '__pycache__', 'out', 'output', 'backup', 'node_modules'),
  [switch]$ExcludeZipFiles = $true
)

$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$stamp = Get-Date -Format 'yyyy-MM-dd_HHmmss'
$outDirAbs = (Join-Path $repoRoot $OutDir)
New-Item -ItemType Directory -Path $outDirAbs -Force | Out-Null
$zipPath = Join-Path $outDirAbs ("{0}_{1}.zip" -f $Prefix, $stamp)

# Normalize excludes to lower-case for comparisons
$excludeNames = @($ExcludeFolderNames | ForEach-Object { $_.ToLowerInvariant() })

function Should-Exclude([string]$fullPath) {
  $p = ($fullPath -replace '/', '\\')

  # Exclude folder segments by name
  $parts = $p.Split('\\') | Where-Object { $_ -ne '' }
  foreach ($part in $parts) {
    if ($excludeNames -contains $part.ToLowerInvariant()) { return $true }
  }

  if ($ExcludeZipFiles) {
    if ($p.ToLowerInvariant().EndsWith('.zip')) { return $true }
  }

  return $false
}

if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$files = Get-ChildItem -LiteralPath $repoRoot -Recurse -File -Force |
  Where-Object { -not (Should-Exclude $_.FullName) }

$zip = [System.IO.Compression.ZipFile]::Open($zipPath, [System.IO.Compression.ZipArchiveMode]::Create)
try {
  foreach ($f in $files) {
    $rel = [System.IO.Path]::GetRelativePath($repoRoot, $f.FullName)
    $entryName = ($rel -replace '\\', '/')
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
      $zip,
      $f.FullName,
      $entryName,
      [System.IO.Compression.CompressionLevel]::Optimal
    ) | Out-Null
  }
}
finally {
  $zip.Dispose()
}

$item = Get-Item -LiteralPath $zipPath
Write-Host "[OK] ZIP created: $($item.FullName)" -ForegroundColor Green
Write-Host "[OK] Size: $([Math]::Round($item.Length/1MB,2)) MB ($($item.Length) bytes)" -ForegroundColor Green
