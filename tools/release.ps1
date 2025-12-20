commit 63df5666ff768c11fce24db4336e342e505b2220
Merge: 64528b0 6088624 a244a8a
Author: Jan Voelker <janv92@gmx.de>
Date:   Sat Dec 20 03:41:33 2025 +0100

    On master: pre-release-failed

diff --cc CHANGELOG.md
index 0b06726,0b06726,0000000..38f0a39
mode 100644,100644,000000..100644
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@@@ -1,53 -1,53 -1,0 +1,54 @@@@
  +# Changelog
  +
  +All notable changes to this project will be documented in this file.
  +
  +## [Unreleased]
+++- 64528b0 feat: release discipline (version + changelog + release script)
  +- 49a33d0 feat: daily runner v1 (report + smoke test)
  +- d696b96 feat: casepack v1 (manifest, index, attachments, validation, smoke test)
  +- 815efa5 feat: supportpack on autopilot failure
  +- 1b573ba harden: e2e statepack path + validation + smoke test
  +- 6a5320d harden: validate statepack zip after creation
  +- 88b3124 harden: validate statepack zip after creation
  +- ad7cd65 autopilot: track statepack output path
  +- ffda0e0 config: enable case_pack with default case_id TEST-001
  +- 57cfaf6 chore: ignore local backup artifacts (*.bak*)
  +- fcf86a4 config: disable case_pack by default
  +- 15e22dc config: set default case_id for autopilot case_pack
  +- 2ff9d9c Harden autopilot steps and add test case registry entry
  +- f3b425e fix: avoid reserved $PID variable in autopilot
  +- 97e22a5 fix: autopilot outer try/finally
  +- 35947fb feat: phase7 dashboards + weekly report + compliance + content templates
  +- d2ee911 chore: restore templates/assets via bootstrap overwrite
  +- 721e526 feat: phase3 ssot registers (finances/tasks/invoices) + invoice pdf + tests
  +- 6d349ff chore: auto-create runtime out/output/exports before audit
  +- a50da23 feat: offline connectors (telegram_export, eml) (#4)
  +- 187bb39 feat: add supportpack generator + vscode tasks
  +- 1c420ba feat: harden autopilot
  +- 10a6b5a feat: add autopilot wrapper
  +- 5ff2dc8 p2 tagging spec (#3)
  +- 1c5aa94 Implement Tagging Spec v1.0 routing
  +- 965fd78 Add file-based connectors and ingest router
  +- d9d5795 ci: gate on vo3lkr verify
  +- 67acb0c ci: publish VO3LK3R_STATEPACK artifact
  +- c901b0d tests: auto-use .venv when reportlab missing (pdf/all)
  +- 0ecc5ec chore: enforce vo3lkr audit in CI
  +- 3658bd9 P0: stabilize canonical layout + evidence manifests
  +- caf2c1d chore: fix gh CI tasks quoting
  +- d228d11 chore: use approved PowerShell verbs
  +- 69d1d9c chore: extend audit + add one-click audit task
  +- ddfc064 chore: add one-click system bootstrap task
  +- 8fecb0c feat: add vo3lkr bootstrap + audit wrapper
  +- c145c9c chore: make gh CI tasks resilient
  +- 7182b7d docs: document unified test runner
  +- 65bba60 test: consolidate smoke and e2e runner
  +- 8ca1d40 chore: stabilize line endings and update README e2e
  +- ce955f5 chore: add one-click automation+smoke task
  +- 09f1c09 chore: add gh task to list CI runs
  +- 2e62692 chore: add gh task for CI logs
  +- 6c433ca chore: streamline workflows and add smoke test
  +- e0b66ba chore: ignore generated outputs
  +- 209ee62 chore: add minimal automation baseline, smoke test, and CI workflow
  +- bcb077d Stabilize PDF pipeline: requirements + one-click runners
  +- a939f86 Initial setup-check project
  +
diff --cc VERSION.txt
index 6e8bf73,6e8bf73,0000000..17e51c3
mode 100644,100644,000000..100644
--- a/VERSION.txt
+++ b/VERSION.txt
@@@@ -1,1 -1,1 -1,0 +1,1 @@@@
-- 0.1.0
+++0.1.1
diff --cc tools/release.ps1
index a339386,a339386,0000000..e909cce
mode 100644,100644,000000..100644
--- a/tools/release.ps1
+++ b/tools/release.ps1
@@@@ -1,92 -1,92 -1,0 +1,93 @@@@
  +[CmdletBinding()]
  +param(
  +  [Parameter(Mandatory = $true)]
  +  [ValidateSet('patch','minor','major')]
  +  [string]$Release
  +)
  +
  +$ErrorActionPreference = 'Stop'
  +
  +$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
  +Push-Location $root
  +try {
  +  function Require-CleanWorkingTree {
  +    $status = git status --short
  +    if ($status) {
  +      throw "Working tree not clean. Resolve before releasing.`n$status"
  +    }
  +  }
  +
  +  function Run-Step([string]$name, [scriptblock]$block) {
  +    Write-Host "[RELEASE] $name" -ForegroundColor Cyan
  +    & $block
  +  }
  +
  +  Require-CleanWorkingTree
  +
  +  $branch = (& git branch --show-current).Trim()
  +  $head = (& git rev-parse HEAD).Trim()
  +
  +  # Gate: smoke tests
  +  Run-Step 'Smoke tests (tools/ci_smoke.ps1)' { & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools/ci_smoke.ps1') }
  +
  +  # Bump version
  +  $versionScript = Join-Path $root 'tools\version.ps1'
--   $newVersion = & pwsh -NoProfile -ExecutionPolicy Bypass -File $versionScript -Bump $Release
+++  $newVersion = (& pwsh -NoProfile -ExecutionPolicy Bypass -File $versionScript -Bump $Release | Select-Object -Last 1).Trim()
+++  if (-not $newVersion) { throw "Version bump failed; no version returned." }
  +  $versionTag = "v$newVersion"
  +
  +  # Update changelog
  +  $changelogScript = Join-Path $root 'tools\changelog.ps1'
  +  Run-Step 'Changelog update' { & pwsh -NoProfile -ExecutionPolicy Bypass -File $changelogScript -Update }
  +  Run-Step 'Changelog finalize' { & pwsh -NoProfile -ExecutionPolicy Bypass -File $changelogScript -Finalize -Version $newVersion }
  +
  +  # Build statepack + supportpack
  +  $statepackPath = ''
  +  Run-Step 'Statepack' {
  +    $spOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\make_repo_root_zip.ps1') -OutDir exports -Prefix 'VO3LK3R_STATEPACK'
  +    $spLine = @($spOut | Select-Object -Last 1)
  +    $statepackPath = $spLine.Trim()
  +    if (-not $statepackPath) { throw "Statepack path missing" }
  +    if (-not (Test-Path -LiteralPath $statepackPath)) { throw "Statepack not found at $statepackPath" }
  +  }
  +
  +  $supportpackPath = ''
  +  Run-Step 'Supportpack' {
  +    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\supportpack.ps1') -Verify:$false -Smoke:$false -BuildStatepack:$false
  +    $supportpack = Get-ChildItem -LiteralPath (Join-Path $root 'exports') -Filter 'VO3LK3R_SUPPORTPACK_*.zip' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
  +    if (-not $supportpack) { throw "Supportpack not created" }
  +    $supportpackPath = $supportpack.FullName
  +  }
  +
  +  # Prepare release artifact + metadata
  +  $releaseDir = Join-Path $root 'output/releases'
  +  if (-not (Test-Path -LiteralPath $releaseDir)) { New-Item -ItemType Directory -Path $releaseDir -Force | Out-Null }
  +  $releaseZip = Join-Path $releaseDir ("RELEASE_{0}.zip" -f $versionTag)
  +  Copy-Item -LiteralPath $supportpackPath -Destination $releaseZip -Force
  +
  +  $meta = @{
  +    version              = $newVersion
  +    tag                  = $versionTag
  +    branch               = $branch
  +    git_head             = $head
  +    statepack_path       = $statepackPath
  +    supportpack_path     = $supportpackPath
  +    release_artifact_path= $releaseZip
  +    created_at           = (Get-Date).ToString('o')
  +  }
  +  $metaPath = Join-Path $releaseDir ("RELEASE_{0}.json" -f $versionTag)
  +  $meta | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $metaPath -Encoding utf8
  +
  +  # Commit + tag
  +  git add VERSION.txt CHANGELOG.md
  +  git commit -m "release: $versionTag"
  +  git tag $versionTag
  +
  +  Write-Host "RELEASE_VERSION=$versionTag" -ForegroundColor Green
  +  Write-Host "STATEPACK_PATH=$statepackPath" -ForegroundColor Green
  +  Write-Host "SUPPORTPACK_PATH=$supportpackPath" -ForegroundColor Green
  +  Write-Host "RELEASE_ARTIFACT_PATH=$releaseZip" -ForegroundColor Green
  +}
  +finally {
  +  Pop-Location
  +}
diff --cc tools/version.ps1
index 9a22c7e,9a22c7e,0000000..f49e692
mode 100644,100644,000000..100644
--- a/tools/version.ps1
+++ b/tools/version.ps1
@@@@ -1,57 -1,57 -1,0 +1,59 @@@@
  +[CmdletBinding()]
  +param(
  +  [switch]$Get,
  +  [switch]$Print,
  +  [ValidateSet('patch','minor','major')]
  +  [string]$Bump
  +)
  +
  +$ErrorActionPreference = 'Stop'
  +
  +$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
  +$versionFile = Join-Path $root 'VERSION.txt'
  +
  +function Get-Version {
  +  if (-not (Test-Path -LiteralPath $versionFile)) {
  +    return '0.1.0'
  +  }
  +  $txt = (Get-Content -LiteralPath $versionFile -Raw).Trim()
  +  if (-not $txt) { return '0.1.0' }
  +  return $txt
  +}
  +
  +function Write-Version([string]$ver) {
  +  Set-Content -LiteralPath $versionFile -Value $ver -Encoding utf8
  +}
  +
  +function Bump-Version([string]$current, [string]$kind) {
  +  $parts = $current -split '\.'
  +  while ($parts.Count -lt 3) { $parts += '0' }
  +  [int]$major = $parts[0]
  +  [int]$minor = $parts[1]
  +  [int]$patch = $parts[2]
  +
  +  switch ($kind) {
  +    'major' { $major++; $minor = 0; $patch = 0 }
  +    'minor' { $minor++; $patch = 0 }
  +    default { $patch++ }
  +  }
  +
  +  return "{0}.{1}.{2}" -f $major, $minor, $patch
  +}
  +
  +$current = Get-Version
  +
  +if ($Bump) {
  +  $next = Bump-Version -current $current -kind $Bump
  +  Write-Version -ver $next
  +  $current = $next
  +}
  +
+++$emitted = $false
  +if ($Print) {
  +  Write-Output "VO3LK3R_VERSION=$current"
+++  $emitted = $true
  +}
  +
-- if ($Get -or (-not $Bump -and -not $Print)) {
+++if ($Bump -or $Get -or -not $emitted) {
  +  Write-Output $current
  +}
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
    $statepackPath = $spLine.Trim()
    if (-not $statepackPath) { throw "Statepack path missing" }
    if (-not (Test-Path -LiteralPath $statepackPath)) { throw "Statepack not found at $statepackPath" }
  }

  $supportpackPath = ''
  Run-Step 'Supportpack' {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\supportpack.ps1') -Verify:$false -Smoke:$false -BuildStatepack:$false
    $supportpack = Get-ChildItem -LiteralPath (Join-Path $root 'exports') -Filter 'VO3LK3R_SUPPORTPACK_*.zip' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if (-not $supportpack) { throw "Supportpack not created" }
    $supportpackPath = $supportpack.FullName
  }

  # Prepare release artifact + metadata
  $releaseDir = Join-Path $root 'output/releases'
  if (-not (Test-Path -LiteralPath $releaseDir)) { New-Item -ItemType Directory -Path $releaseDir -Force | Out-Null }
  $releaseZip = Join-Path $releaseDir ("RELEASE_{0}.zip" -f $versionTag)
  Copy-Item -LiteralPath $supportpackPath -Destination $releaseZip -Force

  $meta = @{
    version              = $newVersion
    tag                  = $versionTag
    branch               = $branch
    git_head             = $head
    statepack_path       = $statepackPath
    supportpack_path     = $supportpackPath
    release_artifact_path= $releaseZip
    created_at           = (Get-Date).ToString('o')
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
