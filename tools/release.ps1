[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)]
  [ValidateSet('patch','minor','major')]
  [string]$Release
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  function Require-CleanWorkingTree {
    $status = git status --short
    if ($status) {
      throw "Working tree not clean. Resolve before releasing.`n$status"
    }
  }

  function Run-Step([string]$name, [scriptblock]$block) {
    Write-Host "[RELEASE] $name" -ForegroundColor Cyan
    & $block
  }

  Require-CleanWorkingTree

  $branch = (& git branch --show-current).Trim()
  $head = (& git rev-parse HEAD).Trim()

  # Gate: smoke tests
  Run-Step 'Smoke tests (tools/ci_smoke.ps1)' { & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools/ci_smoke.ps1') }

  # Bump version
  $versionScript = Join-Path $root 'tools\version.ps1'
  $newVersion = (& pwsh -NoProfile -ExecutionPolicy Bypass -File $versionScript -Bump $Release | Select-Object -Last 1).Trim()
  if (-not $newVersion) { throw "Version bump failed; no version returned." }
  $versionTag = "v$newVersion"

  # Update changelog
  $changelogScript = Join-Path $root 'tools\changelog.ps1'
  Run-Step 'Changelog update' { & pwsh -NoProfile -ExecutionPolicy Bypass -File $changelogScript -Update }
  Run-Step 'Changelog finalize' { & pwsh -NoProfile -ExecutionPolicy Bypass -File $changelogScript -Finalize -Version $newVersion }

  # Build statepack + supportpack
  $statepackPath = ''
  Run-Step 'Statepack' {
    $spOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\make_repo_root_zip.ps1') -OutDir exports -Prefix 'VO3LK3R_STATEPACK'
    $spLine = @($spOut | Select-Object -Last 1)
    $path = $spLine.Trim()
    if (-not $path) { throw "Statepack path missing" }
    if (-not (Test-Path -LiteralPath $path)) { throw "Statepack not found at $path" }
    Set-Variable -Name statepackPath -Value $path -Scope Script
  }

  $supportpackPath = ''
  Run-Step 'Supportpack' {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\supportpack.ps1') -Verify:$false -Smoke:$false -BuildStatepack:$false
    $supportpack = Get-ChildItem -LiteralPath (Join-Path $root 'exports') -Filter 'VO3LK3R_SUPPORTPACK_*.zip' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if (-not $supportpack) { throw "Supportpack not created" }
    Set-Variable -Name supportpackPath -Value $supportpack.FullName -Scope Script
  }

  # Prepare release artifact + metadata
  $releaseDir = Join-Path $root 'output/releases'
  if (-not (Test-Path -LiteralPath $releaseDir)) { New-Item -ItemType Directory -Path $releaseDir -Force | Out-Null }
  $releaseZip = Join-Path $releaseDir ("RELEASE_{0}.zip" -f $versionTag)
  if (-not $supportpackPath) { throw "Supportpack path missing after build." }
  Copy-Item -LiteralPath $supportpackPath -Destination $releaseZip -Force

  $meta = @{
    version               = $newVersion
    tag                   = $versionTag
    branch                = $branch
    git_head              = $head
    statepack_path        = $statepackPath
    supportpack_path      = $supportpackPath
    release_artifact_path = $releaseZip
    created_at            = (Get-Date).ToString('o')
  }
  $metaPath = Join-Path $releaseDir ("RELEASE_{0}.json" -f $versionTag)
  $meta | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $metaPath -Encoding utf8

  # Commit + tag
  git add VERSION.txt CHANGELOG.md
  git commit -m "release: $versionTag"
  git tag $versionTag

  Write-Host "RELEASE_VERSION=$versionTag" -ForegroundColor Green
  Write-Host "STATEPACK_PATH=$statepackPath" -ForegroundColor Green
  Write-Host "SUPPORTPACK_PATH=$supportpackPath" -ForegroundColor Green
  Write-Host "RELEASE_ARTIFACT_PATH=$releaseZip" -ForegroundColor Green
}
finally {
  Pop-Location
}
