param(
    [string]$PackageId = "RQ-001",
    [Parameter(Mandatory = $true)]
    [string]$VideoFile,
    [Parameter(Mandatory = $true)]
    [string]$Title,
    [string]$DescriptionFile = "",
    [string]$ThumbnailFile = "",
    [string]$Tags = "KI Fehler,Online Einkommen,KI Einsteiger,Workflow",
    [ValidateSet("private", "unlisted", "public")]
    [string]$Privacy = "private",
    [switch]$Execute
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$queuePath = Join-Path $root "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine/REVIEW_QUEUE_CONTROLLED_PUBLISH_DE.md"
$reportPath = Join-Path $root "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine/PUBLISH_EXECUTION_$(Get-Date -Format 'yyyy-MM-dd')_DE.md"

if (-not (Test-Path $queuePath)) {
    throw "Queue-Datei fehlt: $queuePath"
}

$queue = Get-Content $queuePath -Raw
$line = ($queue -split "`n" | Where-Object { $_ -match "^\|\s*$PackageId\s*\|" } | Select-Object -First 1)
if (-not $line) {
    throw "Paket nicht in Queue gefunden: $PackageId"
}
if ($line -notmatch "APPROVED_FOR_UPLOAD_PREP" -or $line -notmatch "MANUELL_FREIGEGEBEN") {
    throw "Abbruch: Paket ist nicht fuer Upload-Vorbereitung freigegeben."
}

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

if (-not $env:YOUTUBE_CLIENT_ID -or -not $env:YOUTUBE_CLIENT_SECRET -or -not $env:YOUTUBE_REFRESH_TOKEN) {
    $envScript = Join-Path $root "output\autopilot\youtube_env.ps1"
    if (Test-Path $envScript) {
        . $envScript
    }
}

Write-Host "1/4 Guardian Scan"
& $py (Join-Path $root "tools\gitguardian_autopilot\guardian.py") scan
if ($LASTEXITCODE -ne 0) { throw "Guardian Scan fehlgeschlagen." }

Write-Host "2/4 Decision Ledger Eintrag"
$decision = "GO PUBLISH Lauf fuer $PackageId (controlled)"
& $py (Join-Path $root "tools\decision_log_append.py") --actor "Codex" --decision $decision --risk_level "HIGH" --reason "C-Klasse: public publish" --expected_outcome "Upload nur bei erfolgreichen Checks" --tags "revenue,publish,c_class" --evidence "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine/RQ-001_UPLOAD_PREP_PACKET_2026-02-24_DE.md"
if ($LASTEXITCODE -ne 0) { throw "Decision Ledger Eintrag fehlgeschlagen." }

Write-Host "3/4 Upload Runner"
$args = @(
    (Join-Path $root "tools\youtube_upload_once.py"),
    "--package-id", $PackageId,
    "--video-file", $VideoFile,
    "--title", $Title,
    "--tags", $Tags,
    "--privacy", $Privacy
)
if ($DescriptionFile) {
    $args += @("--description-file", $DescriptionFile)
}
if ($ThumbnailFile) {
    $args += @("--thumbnail-file", $ThumbnailFile)
}
if ($Execute) {
    $args += "--execute"
}

$out = & $py @args 2>&1 | Out-String
$ok = ($LASTEXITCODE -eq 0)

Write-Host "4/4 Report schreiben"
$date = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$mode = if ($Execute) { "EXECUTE" } else { "DRY_RUN" }
$status = if ($ok) { "ERFOLG" } else { "ABGEBROCHEN" }
$body = @"
# Publish Execution Report (DE)
Datum: $(Get-Date -Format 'yyyy-MM-dd')
Zeit: $date
Paket: $PackageId
Modus: $mode
Status: $status

## Output
$([string]::new('-', 20))
$out
$([string]::new('-', 20))
"@
$body | Set-Content -Path $reportPath -Encoding UTF8

if (-not $ok) {
    throw "Publish-Lauf fehlgeschlagen. Siehe Report: $reportPath"
}

Write-Host "Fertig: $reportPath"
Write-Host "Naechste Schritte: 1) Report pruefen. 2) Bei Execute URL dokumentieren."
