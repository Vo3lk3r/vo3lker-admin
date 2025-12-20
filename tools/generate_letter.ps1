[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)][string]$CaseId,
  [ValidateSet('Nachreichung','Widerspruch','Antrag','Fristverlaengerung','Stellungnahme')]
  [string]$LetterType = 'Nachreichung',
  [string]$Subject,
  [string]$BodyPath,
  [string]$OutDir,
  [ValidateSet('soft','strict')]
  [string]$Mode = 'soft'
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

function New-Dir([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) {
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
  }
}

function Read-FirstLine([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) { return $null }
  return Get-Content -LiteralPath $Path | Where-Object { $_.Trim() } | Select-Object -First 1
}

function Get-CaseRow([string]$caseId) {
  $regPath = Join-Path $root '01_SYSTEM/registers/legal_cases.csv'
  if (-not (Test-Path -LiteralPath $regPath)) {
    if ($Mode -eq 'strict') { throw "Register fehlt: $regPath" }
    return $null
  }
  $rows = @(Import-Csv -LiteralPath $regPath | Where-Object { $_ })
  return $rows | Where-Object { $_.id -eq $caseId -or $_.case_id -eq $caseId } | Select-Object -First 1
}

function Get-Deadline([string]$caseId) {
  $deadPath = Join-Path $root '01_SYSTEM/registers/deadlines.csv'
  if (-not (Test-Path -LiteralPath $deadPath)) { return $null }
  $rows = @(Import-Csv -LiteralPath $deadPath | Where-Object { $_ })
  $match = $rows | Where-Object { $_.source_ref -eq $caseId -or $_.case_id -eq $caseId } |
    Sort-Object { [datetime]::Parse($_.due_date) } | Select-Object -First 1
  return $match
}

$caseRow = Get-CaseRow -caseId $CaseId
if (-not $caseRow -and $Mode -eq 'strict') {
  throw "CaseId '$CaseId' nicht im Register gefunden."
}

$today = Get-Date -Format 'yyyy-MM-dd'

$caseDir = Join-Path $root ("01_SYSTEM/cases/{0}" -f $CaseId)
if (-not $OutDir) {
  $OutDir = Join-Path $caseDir '04_EXPORT'
}
else {
  if (-not ([System.IO.Path]::IsPathRooted($OutDir))) {
    $OutDir = Join-Path $root ($OutDir -replace '\<case_id\>', $CaseId)
  }
}
New-Dir -Path $OutDir

$subject = $Subject
if (-not $subject) {
  $title = $caseRow?.title
  $subject = switch ($LetterType) {
    'Widerspruch'        { "Widerspruch zu Vorgang $CaseId" }
    'Antrag'             { "Antrag im Vorgang $CaseId" }
    'Fristverlaengerung' { "Fristverlaengerung zu Vorgang $CaseId" }
    'Stellungnahme'      { "Stellungnahme zu Vorgang $CaseId" }
    default              { "Nachreichung zu Vorgang $CaseId" }
  }
  if ($title) { $subject = "$subject - $title" }
}

$senderLine = Read-FirstLine (Join-Path $root '01_SYSTEM/base/BASE_SYSTEM.md')
if (-not $senderLine) {
  $senderLine = 'Absender: Vorname Nachname, Strasse 1, 12345 Ort, email@example.com, Tel. 0123-456789'
}

$authority = $caseRow?.authority
if (-not $authority) { $authority = 'Empfaenger: Behoerde/Jobcenter (Adresse unbekannt)' }
if ($Mode -eq 'strict' -and $authority -match 'unbekannt') { throw "Empfaenger fehlt fuer CaseId $CaseId" }

$aktenzeichen = $caseRow?.aktenzeichen

$deadline = Get-Deadline -caseId $CaseId
$deadlineBlock = $null
if ($deadline) {
  $due = $deadline.due_date
  $title = $deadline.title
  $deadlineBlock = "- Faelligkeit: $due ($title)"
}

$body = ''
if ($BodyPath) {
  if (-not (Test-Path -LiteralPath $BodyPath)) {
    if ($Mode -eq 'strict') { throw "BodyPath nicht gefunden: $BodyPath" }
  }
  else {
    $body = Get-Content -LiteralPath $BodyPath -Raw
  }
}
if (-not $body) {
  $body = switch ($LetterType) {
    'Widerspruch' {
@"
hiermit lege ich Widerspruch gegen den oben genannten Bescheid ein. Bitte bestaetigen Sie den Eingang und pruefen Sie den Vorgang erneut.
"@
    }
    'Antrag' {
@"
hiermit stelle ich den oben genannten Antrag. Bitte informieren Sie mich ueber die naechsten Schritte und etwaige fehlende Unterlagen.
"@
    }
    'Fristverlaengerung' {
@"
ich beantrage eine Fristverlaengerung fuer den oben genannten Vorgang. Bitte bestaetigen Sie die neue Frist und teilen Sie mit, ob weitere Angaben erforderlich sind.
"@
    }
    'Stellungnahme' {
@"
hiermit nehme ich Stellung zum oben genannten Vorgang. Bitte beruecksichtigen Sie die beigefuegten Hinweise und Unterlagen.
"@
    }
    default {
@"
anbei reiche ich ergaenzende Unterlagen fuer den oben genannten Vorgang nach. Bitte bestaetigen Sie den Eingang und geben Sie Bescheid, falls weitere Informationen benoetigt werden.
"@
    }
  }
}

$evidenceDir = Join-Path $caseDir '03_EVIDENCE'
$intakeDir = Join-Path $caseDir '00_INTAKE'
$attachments = @()
foreach ($dir in @($evidenceDir, $intakeDir)) {
  if (-not (Test-Path -LiteralPath $dir)) { continue }
  Get-ChildItem -LiteralPath $dir -File -Recurse | ForEach-Object {
    $rel = $_.FullName.Substring($caseDir.Length).TrimStart('\','/')
    $attachments += [pscustomobject]@{
      name = $_.Name
      path = $rel
      size = [Math]::Round($_.Length / 1KB, 1)
      date = $_.LastWriteTime.ToString('yyyy-MM-dd')
    }
  }
}

$letterName = "LETTER_{0}_{1}_{2}.md" -f $CaseId, $today, $LetterType
$letterPath = Join-Path $OutDir $letterName
$attachName = "ATTACHMENTS_{0}_{1}.md" -f $CaseId, $today
$attachPath = Join-Path $OutDir $attachName

$lines = @()
$lines += "Absender"
$lines += $senderLine
$lines += ""
$lines += "Empfaenger"
$lines += $authority
$lines += ""
$lines += "Datum: $today"
$lines += "Betreff: $subject"
if ($aktenzeichen) { $lines += "Aktenzeichen: $aktenzeichen" }
$lines += ""
$lines += "Sehr geehrte Damen und Herren,"
$lines += ""
$lines += $body.Trim()
$lines += ""
$lines += "Fristen"
if ($deadlineBlock) { $lines += $deadlineBlock } else { $lines += "- keine Frist bekannt" }
$lines += ""
$lines += "Anlagen"
if ($attachments.Count -gt 0) {
  foreach ($a in $attachments) {
    $lines += "- $($a.name) ($($a.size) KB, $($a.date))"
  }
}
else {
  $lines += "- keine"
}
$lines += ""
$lines += "Mit freundlichen Gruessen"
$lines += ""
$lines += ($senderLine -replace '^Absender:\s*','')

$lines | Set-Content -LiteralPath $letterPath -Encoding utf8

$attachLines = @()
$attachLines += "# Anlagenverzeichnis ($CaseId)"
$attachLines += ""
if ($attachments.Count -gt 0) {
  foreach ($a in $attachments) {
    $attachLines += "- $($a.name) | $($a.path) | $($a.size) KB | $($a.date)"
  }
}
else {
  $attachLines += "- keine Anlagen vorhanden"
}
$attachLines | Set-Content -LiteralPath $attachPath -Encoding utf8

$lastDir = Join-Path $root 'output/letters'
New-Dir -Path $lastDir
$meta = @{
  case_id = $CaseId
  path    = $letterPath
  ts      = (Get-Date).ToString('o')
}
Set-Content -LiteralPath (Join-Path $lastDir 'letter_last.json') -Value ($meta | ConvertTo-Json -Depth 5) -Encoding utf8

Write-Host "LETTER_PATH=$letterPath" -ForegroundColor Cyan
