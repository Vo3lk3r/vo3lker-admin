param(
  # Optional: specific weekly run folder (e.g. "2025-12-21_005608"). If empty, newest is used.
  [string]$WeekStamp = "",
  # Recipient label (appears in Anschreiben + filenames)
  [string]$Recipient = "Jobcenter",
  # Subject line (Betreff)
  [string]$Subject = "Wochenbericht – eigenständige Entwicklungs- und Automatisierungstätigkeit",
  # Sender block
  [string]$SenderName = "Jan Völker",
  [string]$SenderLine1 = "",
  [string]$SenderLine2 = "",
  [string]$SenderLine3 = "",
  [string]$SenderEmail = "",
  # How many newest pack zips to attach
  [int]$ZipCount = 6
)

$ErrorActionPreference = "Stop"

function EnsureDir([string]$p) {
  if (-not (Test-Path $p)) { New-Item -ItemType Directory -Force -Path $p | Out-Null }
}

function Has($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

$repo = (git rev-parse --show-toplevel).Trim()
Set-Location $repo

# 1) Resolve weekly folder
$weeklyRoot = Join-Path $repo "reports\weekly"
if (-not (Test-Path $weeklyRoot)) { throw "Weekly root not found: $weeklyRoot" }

if ([string]::IsNullOrWhiteSpace($WeekStamp)) {
  $latest = Get-ChildItem -Path $weeklyRoot -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $latest) { throw "No weekly folders found in $weeklyRoot" }
  $WeekStamp = $latest.Name
}

$weekDir = Join-Path $weeklyRoot $WeekStamp
if (-not (Test-Path $weekDir)) { throw "Weekly folder not found: $weekDir" }

# 2) Locate key artifacts (best-effort)
$weeklyReportPdf = Join-Path $weekDir "WEEKLY_REPORT.pdf"
$weeklyReportHtml = Join-Path $weekDir "WEEKLY_REPORT.html"
$weeklyReportMd = Join-Path $weekDir "WEEKLY_REPORT.md"
$autoSummaryJson = Join-Path $weekDir "AUTOPILOT_SUMMARY.json"
$autoSummaryMd = Join-Path $weekDir "AUTOPILOT_SUMMARY.md"
$dashboardHtml = Join-Path $weekDir "LAST_DASHBOARD.html"

# 3) Choose packs (prefer inside weekly folder)
$packs = Get-ChildItem -Path $weekDir -Filter "VO3LK3R_*PACK_*.zip" -ErrorAction SilentlyContinue |
         Sort-Object LastWriteTime -Descending
if (-not $packs -or $packs.Count -eq 0) {
  $packs = Get-ChildItem -Path $repo -Recurse -Filter "VO3LK3R_*PACK_*.zip" -ErrorAction SilentlyContinue |
           Sort-Object LastWriteTime -Descending
}
$packs = $packs | Select-Object -First $ZipCount

# 4) Prepare Behördenpaket folders
$pkgDir = Join-Path $weekDir "behoerdenpaket"
$attDir = Join-Path $pkgDir "ANLAGEN"
EnsureDir $pkgDir
EnsureDir $attDir

# 5) Copy attachments
function CopyIfExists([string]$p, [string]$dest) {
  if (Test-Path $p) { Copy-Item -Force $p -Destination $dest }
}

CopyIfExists $weeklyReportPdf $attDir
CopyIfExists $weeklyReportHtml $attDir
CopyIfExists $weeklyReportMd $attDir
CopyIfExists $autoSummaryJson $attDir
CopyIfExists $autoSummaryMd $attDir
CopyIfExists $dashboardHtml $attDir
foreach ($z in $packs) { Copy-Item -Force $z.FullName -Destination $attDir }

# 6) Build Anschreiben (MD)
$today = Get-Date -Format "yyyy-MM-dd"
$letterMd  = Join-Path $pkgDir "ANSCHREIBEN.md"
$letterPdf = Join-Path $pkgDir "ANSCHREIBEN.pdf"

$senderBlock = @($SenderName, $SenderLine1, $SenderLine2, $SenderLine3) | Where-Object { $_ -and $_.Trim() -ne "" }
$senderText = if ($senderBlock) { ($senderBlock -join "`n") } else { $SenderName }
$emailLine = if ($SenderEmail) { "`nE-Mail: $SenderEmail" } else { "" }

$packLines = if ($packs) {
  ($packs | ForEach-Object { "- $($_.Name) (Stand: $($_.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')))" }) -join "`n"
} else { "- (keine Pack-ZIPs gefunden)" }

$attachments = Get-ChildItem -Path $attDir -File -ErrorAction SilentlyContinue | Sort-Object Name
$attachmentLines = if ($attachments) {
  ($attachments | ForEach-Object { "- $($_.Name)" }) -join "`n"
} else { "- (keine Anlagen gefunden)" }

$body = @"
$senderText$emailLine

An: $Recipient
$today

Betreff: $Subject

Sehr geehrte Damen und Herren,

anbei erhalten Sie den aktuellen Wochenbericht meiner eigenständigen Entwicklungs- und Automatisierungs­aktivitäten.

Kerninhalte:
- Weekly Report (MD/HTML/PDF)
- Autopilot Summary (JSON/MD)
- Dashboard Snapshot (HTML)
- Pakete (Statepack/Supportpack, neueste $ZipCount)

Die Artefakte sind so aufgebaut, dass sie für Nachweis- und Audit-Zwecke nachvollziehbar bleiben.

Mit freundlichen Grüßen
$SenderName

## Anlagen
$attachmentLines

## Pack-ZIPs (neueste $ZipCount)
$packLines
"@

Set-Content -Encoding UTF8 -Path $letterMd -Value $body

# 7) Render PDF via ReportLab (no pandoc)
$py = $null
if (Test-Path ".\.venv\Scripts\python.exe") { $py = ".\.venv\Scripts\python.exe" }
elseif (Has "py") { $py = "py -3" }
elseif (Has "python") { $py = "python" }
else { throw "Python not found (.venv or system python required)." }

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

md_path = Path(r'''$letterMd''')
pdf_path = Path(r'''$letterPdf''')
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
    title="Anschreiben"
)

styles = getSampleStyleSheet()
base = ParagraphStyle("Base", parent=styles["Normal"], fontName=font_name, fontSize=11, leading=14,
                      alignment=TA_LEFT, textColor=colors.black)
title = ParagraphStyle("Title", parent=base, fontSize=15, leading=19, spaceAfter=8)
h2 = ParagraphStyle("H2", parent=base, fontSize=13, leading=16, spaceBefore=8, spaceAfter=4)

story = []
first_title = True
for l in cleaned:
    if not l.strip():
        continue
    if re.match(r'^(Wochenbericht|WEEKLY|Betreff)', l, re.IGNORECASE) and first_title:
        story.append(Paragraph(l, title))
        story.append(Spacer(1, 6))
        first_title = False
        continue
    if re.match(r'^##\\s', l):
        story.append(Paragraph(re.sub(r'^##\\s+', '', l), h2))
    else:
        esc = (l.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'))
        story.append(Paragraph(esc, base))
    story.append(Spacer(1, 4))

doc.build(story)
print(str(pdf_path))
"@

& $py -c $code | Out-Null
if (-not (Test-Path $letterPdf)) { throw "PDF not created: $letterPdf" }

Write-Host "`n=== BEHOERDENPAKET DONE ==="
Write-Host "Folder: $pkgDir"
Write-Host "Letter MD: $letterMd"
Write-Host "Letter PDF: $letterPdf"
Write-Host "Attachments dir: $attDir"

# Machine-readable line
Write-Output ("BEHOERDENPAKET_PATH=" + $pkgDir)
