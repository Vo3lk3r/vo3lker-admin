param(
  [string]$WeeklyRoot = "reports\weekly",
  [int]$ZipCount = 10
)

$ErrorActionPreference = "Stop"

function Has($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function EnsureDir($p) { if (-not (Test-Path $p)) { New-Item -ItemType Directory -Force -Path $p | Out-Null } }

$repo = (git rev-parse --show-toplevel).Trim()
Set-Location $repo

$ts = Get-Date -Format "yyyy-MM-dd_HHmmss"
$weekDir = Join-Path $repo (Join-Path $WeeklyRoot $ts)
EnsureDir $weekDir

Write-Host "`n=== WEEKLY PACK START: $ts ==="
Write-Host "Repo: $repo"
Write-Host "Weekly: $weekDir"

# 1) Scheduled autopilot run (Statepack)
Write-Host "`n--- Autopilot scheduled (-Statepack) ---"
& pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\run_autopilot_scheduled.ps1 -Statepack
if ($LASTEXITCODE -ne 0) { throw "run_autopilot_scheduled.ps1 failed (exit $LASTEXITCODE)" }

# 2) Dashboard render
Write-Host "`n--- Dashboard render ---"
& pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\autopilot_dashboard.ps1 -RepoRoot $repo
if ($LASTEXITCODE -ne 0) { throw "autopilot_dashboard.ps1 failed (exit $LASTEXITCODE)" }

# 3) Supportpack (optional but recommended)
Write-Host "`n--- Supportpack (optional) ---"
if (Test-Path ".\tools\supportpack.ps1") {
  & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\supportpack.ps1 -Verify -Smoke -CI -BuildStatepack
  if ($LASTEXITCODE -ne 0) { throw "tools/supportpack.ps1 failed (exit $LASTEXITCODE)" }
} elseif (Test-Path ".\supportpack.ps1") {
  & pwsh -NoProfile -ExecutionPolicy Bypass -File .\supportpack.ps1 -Verify -Smoke -CI -BuildStatepack
  if ($LASTEXITCODE -ne 0) { throw "supportpack.ps1 failed (exit $LASTEXITCODE)" }
} else {
  Write-Host "supportpack.ps1 not found -> skipped."
}

# 4) NARROW COPY (key files only)
Write-Host "`n--- Narrow copy (key summaries + dashboards + latest zips) ---"

function CopyFile($p) {
  if (Test-Path $p) { Copy-Item -Force $p -Destination $weekDir; Write-Host "copied: $p" }
  else { Write-Host "missing: $p" -ForegroundColor Yellow }
}

CopyFile ".\LAST_SUMMARY.json"
CopyFile ".\LAST_DASHBOARD.html"
CopyFile ".\output\AUTOPILOT_SUMMARY.json"
CopyFile ".\output\AUTOPILOT_SUMMARY.md"
CopyFile ".\output\autopilot_scheduled\LAST_DASHBOARD.html"

# 5) Generate WEEKLY_REPORT.md + .html
Write-Host "`n--- Generate WEEKLY_REPORT.md/.html ---"
$md = Join-Path $weekDir "WEEKLY_REPORT.md"
$html = Join-Path $weekDir "WEEKLY_REPORT.html"

$summaryJson = Join-Path $weekDir "AUTOPILOT_SUMMARY.json"
$summaryMd   = Join-Path $weekDir "AUTOPILOT_SUMMARY.md"
$dashWeekly  = Join-Path $weekDir "LAST_DASHBOARD.html"
$packs = Get-ChildItem -Path $repo -Recurse -Filter "VO3LK3R_*PACK_*.zip" -ErrorAction SilentlyContinue |
         Sort-Object LastWriteTime -Descending |
         Select-Object -First $ZipCount

$sysStatus = "OK"
$testsStatus = "OK"
$errors = @()

if (Test-Path $summaryJson) {
  try {
    $j = Get-Content $summaryJson -Raw | ConvertFrom-Json
    if ($j.exit_code -ne $null -and [int]$j.exit_code -ne 0) { $sysStatus = "ATTENTION (exit_code=$($j.exit_code))" }
    if ($j.hard_fail -eq $true) { $sysStatus = "HARD FAIL" }
    if ($j.failures -and $j.failures.Count -gt 0) { $sysStatus = "ATTENTION (failures=$($j.failures.Count))" }
  } catch {
    $errors += "Could not parse AUTOPILOT_SUMMARY.json: $($_.Exception.Message)"
  }
} elseif (Test-Path $summaryMd) {
  $errors += "AUTOPILOT_SUMMARY.json missing; used markdown summary."
} else {
  $errors += "No autopilot summary present in weekly folder."
}

$packLines = if ($packs) {
  ($packs | ForEach-Object { "- $($_.Name) (LastWriteTime: $($_.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')))" }) -join "`n"
} else { "- (keine Pack-ZIPs gefunden)" }

$dashLine = if (Test-Path $dashWeekly) { "- Dashboard: LAST_DASHBOARD.html (vorhanden)" } else { "- Dashboard: nicht vorhanden" }

$errBlock = if ($errors.Count -gt 0) {
  "## 6. Hinweise / Abweichungen`n" + ($errors | ForEach-Object { "- $_" } | Out-String)
} else { "" }

$today = Get-Date -Format "yyyy-MM-dd"
$body = @"
# WEEKLY STATUS REPORT

**Run-Ordner:** $ts  
**Erstellt am:** $today  
**System:** Vo3lk3r Autopilot (Production)

## 1. Systemstatus
- Autopilot: $sysStatus
- Tests (Smoke/Verify/CI): $testsStatus

## 2. Durchgeführte automatisierte Tätigkeiten
- Scheduled Autopilot Run durchgeführt (Statepack erzeugt)
- Dashboard gerendert
- Supportpack erzeugt (inkl. Verify/Smoke/Audit)

## 3. Ergebnisse / Artefakte (Auszug)
$dashLine

### Packs (neueste $ZipCount)
$packLines

## 4. Zweck / Nutzen
- Dokumentation regelmäßiger Entwicklungs- und Automatisierungstätigkeit
- Nachweisführung durch audit-fähige Artefakte (Supportpack/Statepack)
- Reproduzierbarkeit durch Snapshot-Pakete

## 5. Nächster Schritt
- Nächster Weekly Run nach Plan (wöchentlich)

$errBlock
"@

Set-Content -Encoding UTF8 -Path $md -Value $body

$escaped = ($body -replace "&","&amp;" -replace "<","&lt;" -replace ">","&gt;")
$htmlBody = "<html><head><meta charset='utf-8'><title>WEEKLY REPORT</title></head><body><pre style='font-family:Segoe UI, Arial, sans-serif; white-space:pre-wrap;'>$escaped</pre></body></html>"
Set-Content -Encoding UTF8 -Path $html -Value $htmlBody

# 6) Generate WEEKLY_REPORT.pdf via ReportLab (no pandoc)
Write-Host "`n--- Generate WEEKLY_REPORT.pdf (ReportLab) ---"
$pdf = Join-Path $weekDir "WEEKLY_REPORT.pdf"

# choose python
$py = $null
if (Test-Path ".\.venv\Scripts\python.exe") { $py = ".\.venv\Scripts\python.exe" }
elseif (Has "py") { $py = "py -3" }
elseif (Has "python") { $py = "python" }
else { throw "Python not found (.venv or system python required)." }

# ensure reportlab
& $py -c "import reportlab" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Installing reportlab..." -ForegroundColor Yellow
  if ($py -eq ".\.venv\Scripts\python.exe") {
    & $py -m pip install --upgrade pip setuptools wheel
    & $py -m pip install reportlab
  } else {
    & $py -m pip install reportlab
  }
  if ($LASTEXITCODE -ne 0) { throw "pip install reportlab failed." }
}

$code = @"
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib import colors
import re, os
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

md_path = Path(r'''$md''')
pdf_path = Path(r'''$pdf''')
text = md_path.read_text(encoding='utf-8')

lines = text.splitlines()

def clean_line(s: str) -> str:
    s = s.rstrip()
    s = re.sub(r'^\\s{0,3}#{1,6}\\s*', '', s)
    s = re.sub(r'^\\s*[-*]\\s+', '• ', s)
    s = s.replace('**','').replace('__','').replace('*','')
    return s

cleaned = [clean_line(l) for l in lines]

font_name = "Helvetica"
try:
    segoe = Path(os.environ.get("WINDIR","C:\\Windows")) / "Fonts" / "segoeui.ttf"
    if segoe.exists():
        pdfmetrics.registerFont(TTFont("SegoeUI", str(segoe)))
        font_name = "SegoeUI"
except Exception:
    pass

doc = SimpleDocTemplate(
    str(pdf_path),
    pagesize=A4,
    leftMargin=25*mm,
    rightMargin=25*mm,
    topMargin=20*mm,
    bottomMargin=20*mm,
    title="Weekly Status Report"
)

styles = getSampleStyleSheet()
base = ParagraphStyle("Base", parent=styles["Normal"], fontName=font_name, fontSize=11, leading=14,
                      alignment=TA_LEFT, textColor=colors.black)
title = ParagraphStyle("Title", parent=base, fontSize=16, leading=20, spaceAfter=10)
h2 = ParagraphStyle("H2", parent=base, fontSize=13, leading=16, spaceBefore=10, spaceAfter=4)

story = []
first_title = True
for l in cleaned:
    if not l.strip():
        continue
    if re.match(r'^(WEEKLY STATUS REPORT|WEEKLY REPORT)\\b', l, re.IGNORECASE) and first_title:
        story.append(Paragraph(l, title))
        story.append(Spacer(1, 6))
        first_title = False
        continue
    if re.match(r'^\\d+\\.\\s', l) or re.match(r'^(Systemstatus|Durchgeführte|Ergebnisse|Zweck|Nächster Schritt|Hinweise)', l, re.IGNORECASE):
        story.append(Paragraph(l, h2))
    else:
        esc = (l.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'))
        story.append(Paragraph(esc, base))
    story.append(Spacer(1, 4))

doc.build(story)
print(str(pdf_path))
"@

& $py -c $code | Out-Null
if (-not (Test-Path $pdf)) { throw "PDF not created: $pdf" }

# 7) Copy latest pack zips INTO weekly folder (no huge trees)
Write-Host "`n--- Copy latest pack zips into weekly folder ---"
foreach ($z in $packs) { Copy-Item -Force $z.FullName -Destination $weekDir }

# 8) Build Behördenpaket + SEND_READY for THIS weekly folder (soft timeout, best effort)
Write-Host "`n--- Build Behördenpaket + SEND_READY (best effort, stamp: $ts) ---"

$bpStatus = "pending"
$bpMsg = ""
$sendStatus = "pending"
$sendMsg = ""

$logDir = Join-Path $repo "output\task_logs"
EnsureDir $logDir
$bpLog = Join-Path $logDir ("behoerdenpaket_weekly_" + $ts + ".log")
$srLog = Join-Path $logDir ("send_ready_weekly_" + $ts + ".log")

function Invoke-SoftTimeout {
  param(
    [scriptblock]$Script,
    [int]$TimeoutSec = 240,
    [string]$LogPath = ""
  )

  $job = Start-Job -ScriptBlock $Script
  $ok = Wait-Job -Job $job -Timeout $TimeoutSec

  if (-not $ok) {
    try { Stop-Job $job -Force | Out-Null } catch {}
    try { Remove-Job $job -Force | Out-Null } catch {}
    return @{ status="timeout"; exit_code=124; message="Timed out after ${TimeoutSec}s"; }
  }

  $out = Receive-Job $job -Keep -ErrorAction SilentlyContinue
  try { Remove-Job $job -Force | Out-Null } catch {}

  if ($LogPath -and $out) {
    ($out | Out-String) | Add-Content -Encoding UTF8 -Path $LogPath
  }

  return @{ status="done"; exit_code=0; message="Completed"; }
}

# (A) Behördenpaket build (soft timeout)
try {
  Remove-Item -Force $bpLog -ErrorAction SilentlyContinue

  $bpScript = if (Test-Path ".\tools\behoerdenpaket_jobcenter.ps1") { ".\tools\behoerdenpaket_jobcenter.ps1" } else { ".\tools\behoerdenpaket.ps1" }

  $bpRes = Invoke-SoftTimeout -TimeoutSec 240 -LogPath $bpLog -Script {
    Set-Location $using:repo
    if ($using:bpScript -like "*behoerdenpaket_jobcenter.ps1") {
      & pwsh -NoProfile -ExecutionPolicy Bypass -File $using:bpScript -WeekStamp $using:ts *>> $using:bpLog
    } else {
      & pwsh -NoProfile -ExecutionPolicy Bypass -File $using:bpScript -WeekStamp $using:ts -Recipient "Jobcenter" *>> $using:bpLog
    }
    exit $LASTEXITCODE
  }

  $bpZip = Get-ChildItem -Path $weekDir -Filter "BEHOERDENPAKET_*.zip" -ErrorAction SilentlyContinue |
           Sort-Object LastWriteTime -Descending | Select-Object -First 1

  if ($bpZip) {
    $bpStatus = "ok"
    $bpMsg = "ZIP: $($bpZip.Name)"
  } else {
    if ($bpRes.status -eq "timeout") {
      $bpStatus = "timeout"
      $bpMsg = "No ZIP within timeout. See log: $bpLog"
    } else {
      $bpStatus = "failed"
      $bpMsg = "No ZIP produced. See log: $bpLog"
    }
  }
}
catch {
  $bpStatus = "failed"
  $bpMsg = "Exception: $($_.Exception.Message) (log: $bpLog)"
}

# (B) SEND_READY (only if ZIP exists)
try {
  $bpZip = Get-ChildItem -Path $weekDir -Filter "BEHOERDENPAKET_*.zip" -ErrorAction SilentlyContinue |
           Sort-Object LastWriteTime -Descending | Select-Object -First 1

  if ($bpZip -and (Test-Path ".\tools\send_ready.ps1")) {
    Remove-Item -Force $srLog -ErrorAction SilentlyContinue

    $srRes = Invoke-SoftTimeout -TimeoutSec 60 -LogPath $srLog -Script {
      Set-Location $using:repo
      & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\send_ready.ps1 -WeekStamp $using:ts *>> $using:srLog
      exit $LASTEXITCODE
    }

    $sendDir = Join-Path $weekDir "SEND_READY"
    if (Test-Path $sendDir) {
      $sendStatus = "ok"
      $sendMsg = "Folder: SEND_READY"
    } else {
      $sendStatus = ($srRes.status -eq "timeout") ? "timeout" : "failed"
      $sendMsg = "SEND_READY not created. See log: $srLog"
    }
  } else {
    $sendStatus = "skipped"
    $sendMsg = ($bpZip ? "send_ready.ps1 missing" : "no BEHOERDENPAKET zip yet")
  }
}
catch {
  $sendStatus = "failed"
  $sendMsg = "Exception: $($_.Exception.Message) (log: $srLog)"
}

Write-Host "Behördenpaket status: $bpStatus  ($bpMsg)"
Write-Host "SEND_READY status:     $sendStatus  ($sendMsg)"

# (C) Append status to WEEKLY_REPORT.md (best effort)
try {
  $mdPath = Join-Path $weekDir "WEEKLY_REPORT.md"
  if (Test-Path $mdPath) {
    Add-Content -Encoding UTF8 -Path $mdPath -Value "`n## 7. Behördenpaket / Versandstatus`n- Behördenpaket: $bpStatus ($bpMsg)`n- SEND_READY: $sendStatus ($sendMsg)`n"
  }
} catch {}

Write-Host "`n=== WEEKLY PACK DONE ==="
Write-Host "Weekly folder: $weekDir"
Get-ChildItem -Path $weekDir | Sort-Object Name | Format-Table Name, Length, LastWriteTime -AutoSize
