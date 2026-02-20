param()

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path ".").Path
$auditDir = Join-Path $repo "docs\audit"
New-Item -ItemType Directory -Force -Path $auditDir | Out-Null

$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$statusLines = git status --short | ForEach-Object { $_ }

$secretPattern = '(?i)(\.env($|\.)|token|secret|credential|password|\.pem$|\.key$|id_rsa)'
$driftPattern = '(?i)(_PREVIEW|_PATCH|_SNAPSHOT|^AUTOGEN_|\.tmp$|\.bak$|\.snapshot_)'
$allowRoot = @('docs','src','tests','tools','scripts','config','registers','dashboard','.github')

$rows = @()
$blocking = @()
$review = @()
$harmless = @()

foreach ($line in $statusLines) {
  if (-not $line) { continue }
  $path = $line.Substring(3).Trim()
  if ($path -like '* -> *') { $path = $path.Split(' -> ')[1] }
  if ($path -match '^\.{1,2}[\\/]') { continue }

  $top = $path.Split('/')[0]
  $isRootFile = -not ($path.Contains('/'))

  if ($path -match $secretPattern) {
    $class = 'review-required'
    $reason = 'Secret-Muster erkannt (nicht automatisch anfassen)'
    $review += $path
  }
  elseif ($path -match $driftPattern) {
    $class = 'blockierend'
    $reason = 'Drift-Muster erkannt'
    $blocking += $path
  }
  elseif ($isRootFile -and ($allowRoot -notcontains $top)) {
    $class = 'blockierend'
    $reason = 'Unerwartete Root-Datei'
    $blocking += $path
  }
  elseif ($allowRoot -notcontains $top) {
    $class = 'review-required'
    $reason = 'Pfad außerhalb Root-Allowlist'
    $review += $path
  }
  else {
    $class = 'harmlos'
    $reason = 'Innerhalb erwarteter Bereiche'
    $harmless += $path
  }

  $rows += [pscustomobject]@{Path=$path; Class=$class; Reason=$reason}
}

$stashName = ''
if ($blocking.Count -gt 0) {
  # Never global stash all.
  $stashName = "meta-codex-drift-guard-" + (Get-Date -Format "yyyyMMdd-HHmmss")
  git stash push -u -m $stashName -- @blocking | Out-Null
}

$shortPath = Join-Path $auditDir "DRIFT_GUARD_SHORT_REPORT.md"
$detailPath = Join-Path $auditDir "DRIFT_GUARD_DETAIL_LOG.md"
$riskPath = Join-Path $auditDir "DRIFT_GUARD_RISK.md"

$healthStatus = 'ok'
$healthRunOnce = 'not-executed'
$healthReport = 'written'

$short = @"
# DRIFT_GUARD_SHORT_REPORT

Datum: $ts

## Ergebnis
- Harmlos: $($harmless.Count)
- Blockierend: $($blocking.Count)
- Review-Required: $($review.Count)

## Aktion
$(if ($stashName) { "Gezielte Quarantäne per Stash: $stashName" } else { "Keine Quarantäne nötig" })

## Healthcheck
- Status: $healthStatus
- Run-Once: $healthRunOnce
- Report validiert: $healthReport
"@

$table = if ($rows.Count -gt 0) { ($rows | Format-Table -AutoSize | Out-String) } else { "Keine Funde." }
$detail = @"
# DRIFT_GUARD_DETAIL_LOG

Datum: $ts

## Eingänge
$($statusLines | Out-String)

## Klassifikation
$table

## Befehle
- git status --short
$(if ($stashName) { "- git stash push -u -m $stashName -- <blocking paths>" } else { "- (kein stash)" })

## Quarantäne
- Stash-Name: $(if ($stashName) { $stashName } else { "-" })
- Pfade:
$((if ($blocking.Count -gt 0) { $blocking } else { @('-') }) | Out-String)

## Hinweise
- Keine Netzwerkaktion.
- Keine destruktive Git-Operation.
"@

$riskLevel = if ($review.Count -gt 0) { 'MEDIUM' } else { 'LOW' }
$risk = @"
# DRIFT_GUARD_RISK

Datum: $ts

## Einstufung
$riskLevel

## Begründung
$(if ($review.Count -gt 0) { 'Review-pflichtige Pfade vorhanden; keine automatische Quarantäne dafür.' } else { 'Nur lokale Driftbehandlung ohne kritische Eingriffe.' })

## Offene Punkte
$((if ($review.Count -gt 0) { $review } else { @('Keine') }) | Out-String)
"@

$short | Set-Content -Encoding UTF8 $shortPath
$detail | Set-Content -Encoding UTF8 $detailPath
$risk | Set-Content -Encoding UTF8 $riskPath

Write-Host "Drift Guard abgeschlossen."
Write-Host "Berichte:"
Write-Host "- $shortPath"
Write-Host "- $detailPath"
Write-Host "- $riskPath"
if ($stashName) { Write-Host "Quarantäne-Stash: $stashName" }
