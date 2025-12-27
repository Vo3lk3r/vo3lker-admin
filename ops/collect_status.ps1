Param(
  [Parameter(Mandatory=$false)]
  [string]$RepoRoot = "",

  [Parameter(Mandatory=$false)]
  $OutDir = ".\out\ops"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Resolve-OutDirPath {
  param($OutDirValue, [string]$RepoRootValue)

  if ([string]::IsNullOrWhiteSpace($RepoRootValue)) {
    $RepoRootValue = (Get-Location).Path
  }

  $p = $OutDirValue
  if ($null -eq $p) { $p = ".\out\ops" }

  if ($p -is [System.IO.DirectoryInfo]) {
    $p = $p.FullName
  }

  $p = [string]$p

  if (-not [System.IO.Path]::IsPathRooted($p)) {
    $p = Join-Path $RepoRootValue $p
  }

  New-Item -ItemType Directory -Force -Path $p | Out-Null
  return (Resolve-Path -LiteralPath $p).Path
}

$repoRoot = if ($RepoRoot) { (Resolve-Path -LiteralPath $RepoRoot).Path } else { (Get-Location).Path }
$outDirPath = Resolve-OutDirPath -OutDirValue $OutDir -RepoRootValue $repoRoot

$status = [ordered]@{
  created_at = (Get-Date).ToString("s")
  repo_root  = $repoRoot
  cwd        = (Get-Location).Path
  host       = $env:COMPUTERNAME
  user       = $env:USERNAME
  ps_version = $PSVersionTable.PSVersion.ToString()
}

$outFile = Join-Path $outDirPath "status.json"
($status | ConvertTo-Json -Depth 10) | Set-Content -Encoding UTF8 -LiteralPath $outFile

Write-Host "WROTE -> $outFile"
