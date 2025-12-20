[CmdletBinding()]
param(
  [switch]$Get,
  [switch]$Print,
  [ValidateSet('patch','minor','major')]
  [string]$Bump
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$versionFile = Join-Path $root 'VERSION.txt'

function Get-Version {
  if (-not (Test-Path -LiteralPath $versionFile)) {
    return '0.1.0'
  }
  $txt = (Get-Content -LiteralPath $versionFile -Raw).Trim()
  if (-not $txt) { return '0.1.0' }
  return $txt
}

function Write-Version([string]$ver) {
  Set-Content -LiteralPath $versionFile -Value $ver -Encoding utf8
}

function Bump-Version([string]$current, [string]$kind) {
  $parts = $current -split '\.'
  while ($parts.Count -lt 3) { $parts += '0' }
  [int]$major = $parts[0]
  [int]$minor = $parts[1]
  [int]$patch = $parts[2]

  switch ($kind) {
    'major' { $major++; $minor = 0; $patch = 0 }
    'minor' { $minor++; $patch = 0 }
    default { $patch++ }
  }

  return "{0}.{1}.{2}" -f $major, $minor, $patch
}

$current = Get-Version

if ($Bump) {
  $next = Bump-Version -current $current -kind $Bump
  Write-Version -ver $next
  $current = $next
}

$emitted = $false
if ($Print) {
  Write-Output "VO3LK3R_VERSION=$current"
  $emitted = $true
}

if ($Bump -or $Get -or -not $emitted) {
  Write-Output $current
}
