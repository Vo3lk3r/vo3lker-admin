param(
  [switch]$DryRun,
  [switch]$SkipExcludeUpdate
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path ".").Path
$auditDir = Join-Path $repo "docs\audit"
New-Item -ItemType Directory -Force -Path $auditDir | Out-Null

$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

$allowRoot = @("docs", "src", "tests", "tools", "scripts", "config", "registers", "dashboard", ".github")
$secretPattern = '(?i)(\.env($|\.)|token|secret|credential|password|jwt|bearer|\.pem$|\.key$|id_rsa)'
$driftPattern = '(?i)(_PREVIEW|_PATCH|_SNAPSHOT|^AUTOGEN_|\.tmp$|\.bak$|\.snapshot_)'
$deniedArtifactPattern = '(?i)(\.csv$|\.log$|\.sqlite$|\.db$|/logs/|/\.hypothesis/|/\.pytest_cache/|/__pycache__/)'

$excludeMarkerStart = "# workspace-drift-guard:start"
$excludeMarkerEnd = "# workspace-drift-guard:end"
$excludeRules = @(
  "*_PREVIEW*",
  "*_PATCH*",
  "*_SNAPSHOT*",
  "AUTOGEN_*",
  "*.tmp",
  "*.bak",
  "*.snapshot_*"
)

function Test-SafeRepoPath {
  param([string]$Path)
  if ([string]::IsNullOrWhiteSpace($Path)) { return $false }
  $p = $Path.Replace("\", "/")
  if ($p.StartsWith("/") -or $p.StartsWith(".\") -or $p.StartsWith("./")) { return $false }
  if ($p -match '(^|/)\.\.(/|$)') { return $false }
  return $true
}

function Parse-StatusLine {
  param([string]$Line)
  if ([string]::IsNullOrWhiteSpace($Line) -or $Line.Length -lt 4) { return $null }
  $xy = $Line.Substring(0, 2)
  $raw = $Line.Substring(3).Trim()
  if ($raw -like "* -> *") {
    $raw = $raw.Split(" -> ", 2)[1]
  }
  $raw = $raw.Replace("\", "/")
  return [pscustomobject]@{
    XY = $xy
    Path = $raw
    Line = $Line
  }
}

function Add-LocalExcludeRules {
  param(
    [string]$RepoRoot,
    [string]$StartMarker,
    [string]$EndMarker,
    [string[]]$Rules
  )
  $infoDir = Join-Path $RepoRoot ".git\info"
  New-Item -ItemType Directory -Force -Path $infoDir | Out-Null
  $excludePath = Join-Path $infoDir "exclude"
  if (-not (Test-Path $excludePath)) {
    "" | Set-Content -Encoding UTF8 $excludePath
  }
  $content = Get-Content $excludePath -Raw -Encoding UTF8
  if ($content -like "*$StartMarker*") {
    return "Bereits vorhanden"
  }
  $block = @($StartMarker) + $Rules + @($EndMarker, "")
  Add-Content -Path $excludePath -Value ($block -join [Environment]::NewLine) -Encoding UTF8
  return "Ergänzt"
}

$statusRaw = git status --short 2>$null
$statusOk = $LASTEXITCODE -eq 0
$statusLines = @($statusRaw | ForEach-Object { $_ })

$rows = @()
$blocking = @()
$review = @()
$harmless = @()
$warnings = @()

foreach ($line in $statusLines) {
  $parsed = Parse-StatusLine -Line $line
  if ($null -eq $parsed) { continue }

  $path = $parsed.Path
  if (-not (Test-SafeRepoPath -Path $path)) {
    $warnings += "Pfad verworfen (Traversal/ungültig): $path"
    continue
  }

  $top = $path.Split("/")[0]
  $isRootFile = -not ($path.Contains("/"))
  $isUntracked = $parsed.XY.Contains("?")
  $isDrift = $path -match $driftPattern
  $isSecretLike = $path -match $secretPattern
  $isDeniedArtifact = $path -match $deniedArtifactPattern

  if ($isSecretLike) {
    $class = "review-required"
    $reason = "Secret-Muster erkannt (niemals automatisch stashen)"
    $review += $path
  }
  elseif ($isDeniedArtifact) {
    $class = "blockierend"
    $reason = "Denied-Artefakt erkannt"
    $blocking += $path
  }
  elseif ($isUntracked -and $isRootFile -and $isDrift) {
    $class = "blockierend"
    $reason = "Root-Drift-Artefakt (untracked)"
    $blocking += $path
  }
  elseif ($allowRoot -notcontains $top) {
    $class = "blockierend"
    $reason = "Pfad außerhalb Root-Allowlist"
    $blocking += $path
  }
  else {
    $class = "harmlos"
    $reason = "Innerhalb erwarteter Bereiche"
    $harmless += $path
  }

  $rows += [pscustomobject]@{
    Path = $path
    Class = $class
    Reason = $reason
    Status = $parsed.XY
  }
}

$excludeAction = "Übersprungen"
if (-not $SkipExcludeUpdate) {
  $excludeAction = Add-LocalExcludeRules -RepoRoot $repo -StartMarker $excludeMarkerStart -EndMarker $excludeMarkerEnd -Rules $excludeRules
}

$stashName = ""
$quarantined = @()
$runOnceStatus = "ok"
$actionSummary = "Keine Quarantäne nötig"

if ($blocking.Count -gt 0) {
  if ($DryRun) {
    $runOnceStatus = "dry-run"
    $actionSummary = "Dry-Run: Quarantäne simuliert"
  }
  else {
    $stashName = "workspace-drift-guard-" + (Get-Date -Format "yyyyMMdd-HHmmss")
    git stash push -u -m $stashName -- @blocking | Out-Null
    if ($LASTEXITCODE -eq 0) {
      $quarantined = @($blocking)
      $actionSummary = "Gezielte Quarantäne per Stash: $stashName"
    }
    else {
      $runOnceStatus = "fehler"
      $actionSummary = "Quarantäne fehlgeschlagen"
    }
  }
}

$shortPath = Join-Path $auditDir "DRIFT_GUARD_SHORT_REPORT.md"
$detailPath = Join-Path $auditDir "DRIFT_GUARD_DETAIL_LOG.md"
$riskPath = Join-Path $auditDir "DRIFT_GUARD_RISK.md"

$riskLevel = "LOW"
if ($review.Count -gt 0) { $riskLevel = "MEDIUM" }
if ($warnings.Count -gt 0) { $riskLevel = "HIGH" }

$short = @"
# DRIFT_GUARD_SHORT_REPORT

Datum: $ts

## Ergebnis
- Harmlos: $($harmless.Count)
- Blockierend: $($blocking.Count)
- Review-Required: $($review.Count)

## Aktion
$actionSummary

## Lokale Stabilisierung
- .git/info/exclude: $excludeAction

## Healthcheck
- Status: $(if ($statusOk) { "ok" } else { "fehler" })
- Run-Once: $runOnceStatus
- Report validiert: ausstehend
"@

$table = if ($rows.Count -gt 0) { ($rows | Sort-Object Class, Path | Format-Table -AutoSize | Out-String) } else { "Keine Funde." }
$warningsText = if ($warnings.Count -gt 0) { $warnings | Out-String } else { @("Keine") | Out-String }
$quarantinedText = if ($quarantined.Count -gt 0) { $quarantined | Out-String } else { @("-") | Out-String }
$reviewText = if ($review.Count -gt 0) { $review | Out-String } else { @("Keine") | Out-String }
$detail = @"
# DRIFT_GUARD_DETAIL_LOG

Datum: $ts

## Eingänge
$($statusLines | Out-String)

## Klassifikation
$table

## Hinweise/Warnungen
$warningsText

## Befehle
- git status --short
$(if ($DryRun) { "- (dry-run) git stash push -u -m <name> -- <blocking paths>" } elseif ($stashName) { "- git stash push -u -m $stashName -- <blocking paths>" } else { "- (kein stash)" })

## Quarantäne
- Stash-Name: $(if ($stashName) { $stashName } else { "-" })
- Pfade:
$quarantinedText

## Sicherheitsgarantien
- Keine Netzwerkaktion.
- Kein push/merge/rebase/reset/clean.
- Keine Secret-Dateien automatisch ge-stashed.
"@

$risk = @"
# DRIFT_GUARD_RISK

Datum: $ts

## Einstufung
$riskLevel

## Begründung
$(if ($warnings.Count -gt 0) { "Ungültige/verdächtige Pfade erkannt und verworfen." } elseif ($review.Count -gt 0) { "Review-pflichtige Pfade vorhanden; keine automatische Quarantäne dafür." } else { "Nur lokale Driftbehandlung ohne kritische Eingriffe." })

## Offene Punkte
$reviewText
"@

$short | Set-Content -Encoding UTF8 $shortPath
$detail | Set-Content -Encoding UTF8 $detailPath
$risk | Set-Content -Encoding UTF8 $riskPath

$reportsValid = (Test-Path $shortPath) -and (Test-Path $detailPath) -and (Test-Path $riskPath)
$short = $short -replace "Report validiert: ausstehend", ("Report validiert: " + $(if ($reportsValid) { "ok" } else { "fehler" }))
$short | Set-Content -Encoding UTF8 $shortPath

Write-Host "Drift Guard abgeschlossen."
Write-Host "Berichte:"
Write-Host "- $shortPath"
Write-Host "- $detailPath"
Write-Host "- $riskPath"
Write-Host "Nächste Schritte:"
Write-Host "1) DRIFT_GUARD_SHORT_REPORT.md lesen."
Write-Host "2) Review-Required Einträge manuell prüfen."
Write-Host "3) Bei Bedarf Stash mit 'git stash list' und 'git stash show -p' verifizieren."
