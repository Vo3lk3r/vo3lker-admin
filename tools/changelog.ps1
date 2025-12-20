[CmdletBinding()]
param(
  [switch]$Update,
  [switch]$Finalize,
  [string]$Version
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$changelog = Join-Path $root 'CHANGELOG.md'

function Ensure-Changelog {
  if (-not (Test-Path -LiteralPath $changelog)) {
    @(
      '# Changelog'
      ''
      'All notable changes to this project will be documented in this file.'
      ''
      '## [Unreleased]'
      '- (none)'
      ''
    ) | Set-Content -LiteralPath $changelog -Encoding utf8
  }
}

function Get-LogLines {
  $lastTag = ''
  try { $lastTag = (& git -C $root describe --tags --abbrev=0 2>$null).Trim() } catch {}
  $range = if ($lastTag) { "$lastTag..HEAD" } else { '' }
  $args = @('log', '--pretty=format:- %h %s')
  if ($range) { $args += $range }
  $lines = & git -C $root @args
  if (-not $lines) { $lines = @('- (none)') }
  return @($lines -split "`n" | Where-Object { $_ })
}

function Replace-Unreleased([string]$content, [string[]]$lines) {
  $newBlock = "## [Unreleased]`n" + ($lines -join "`n") + "`n"
  if ($content -notmatch '## \[Unreleased\]') {
    return $content + "`n" + $newBlock
  }

  $pattern = '(?s)## \[Unreleased\].*?(?=^## \[|\z)'
  return [regex]::Replace($content, $pattern, $newBlock, 'Multiline')
}

function Finalize-Unreleased([string]$content, [string]$version) {
  $date = (Get-Date).ToString('yyyy-MM-dd')
  $placeholder = '- (none)'

  $matches = [regex]::Matches($content, '(?s)(## \[Unreleased\]\s*)(.*?)(?=^## \[|\z)', 'Multiline')
  if ($matches.Count -eq 0) {
    throw "Unreleased section not found in CHANGELOG."
  }
  $body = $matches[0].Groups[2].Value.Trim()
  $bodyLines = @()
  if ($body) {
    $bodyLines = $body -split "`n" | Where-Object { $_.Trim() }
  }
  if (-not $bodyLines -or ($bodyLines.Count -eq 1 -and $bodyLines[0] -eq $placeholder)) {
    $bodyLines = @($placeholder)
  }

  $newVersionBlock = "## [$version] - $date`n" + ($bodyLines -join "`n") + "`n`n"
  $resetUnreleased = "## [Unreleased]`n- (none)`n`n"

  $rest = ''
  if ($content -match '(?s)^.*?## \[Unreleased\]\s*.*?(?=^## \[|\z)(.*)$') {
    $rest = $Matches[1]
  }

  $prefix = $content -replace '(?s)(## \[Unreleased\]\s*).*', ''
  return $prefix + $resetUnreleased + $newVersionBlock + $rest.TrimStart()
}

Ensure-Changelog
$raw = Get-Content -LiteralPath $changelog -Raw

if ($Update) {
  $logLines = Get-LogLines
  $raw = Replace-Unreleased -content $raw -lines $logLines
  Set-Content -LiteralPath $changelog -Value $raw -Encoding utf8
  Write-Host "[CHANGELOG] Unreleased updated" -ForegroundColor Cyan
}

if ($Finalize) {
  if (-not $Version) { throw "-Version required for -Finalize" }
  $finalized = Finalize-Unreleased -content $raw -version $Version
  Set-Content -LiteralPath $changelog -Value $finalized -Encoding utf8
  Write-Host "[CHANGELOG] Finalized for $Version" -ForegroundColor Cyan
}
