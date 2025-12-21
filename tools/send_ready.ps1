param(
  # Optional: bestimmter Weekly-Ordner (sonst: neuester)
  [string]$WeekStamp = "",
  # Standard-Betreff
  [string]$Subject = "Wochenbericht – Dokumentation eigenständiger Tätigkeit",
  # Absendername
  [string]$SenderName = "Jan Völker"
)

$ErrorActionPreference = "Stop"

$repo = (git rev-parse --show-toplevel).Trim()
Set-Location $repo

$weeklyRoot = Join-Path $repo "reports\weekly"
if (-not (Test-Path $weeklyRoot)) { throw "Weekly root not found." }

if (-not $WeekStamp) {
  $latest = Get-ChildItem $weeklyRoot -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $latest) { throw "No weekly folders found." }
  $WeekStamp = $latest.Name
}

$weekDir = Join-Path $weeklyRoot $WeekStamp
if (-not (Test-Path $weekDir)) { throw "Weekly folder not found: $weekDir" }

# Find Behördenpaket ZIP
$zip = Get-ChildItem $weekDir -Filter "BEHOERDENPAKET_*.zip" |
       Sort-Object LastWriteTime -Descending |
       Select-Object -First 1

if (-not $zip) { throw "No BEHOERDENPAKET ZIP found in $weekDir" }

# Prepare SEND_READY
$sendDir = Join-Path $weekDir "SEND_READY"
New-Item -ItemType Directory -Force -Path $sendDir | Out-Null

Copy-Item -Force $zip.FullName -Destination $sendDir

# Build EMAIL.txt
$emailPath = Join-Path $sendDir "EMAIL.txt"

$email = @"
Betreff: $Subject

Sehr geehrte Damen und Herren,

anbei übersende ich meinen Wochenbericht zur Dokumentation meiner
eigenständigen Entwicklungs- und Automatisierungstätigkeit.

Die beigefügten Unterlagen enthalten:
– den Wochenbericht
– technische Nachweise und Prüfprotokolle
– ergänzende Anlagen

Mit freundlichen Grüßen
$SenderName
"@

Set-Content -Encoding UTF8 -Path $emailPath -Value $email

Write-Host "`n=== SEND_READY DONE ==="
Write-Host "Folder: $sendDir"
Get-ChildItem $sendDir | Format-Table Name, Length, LastWriteTime -AutoSize
