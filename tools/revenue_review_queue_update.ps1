param(
    [Parameter(Mandatory = $true)]
    [string]$Id,
    [Parameter(Mandatory = $true)]
    [ValidateSet("DRAFT_READY", "READY_FOR_REVIEW", "APPROVED_FOR_UPLOAD_PREP", "BLOCKED")]
    [string]$Status,
    [string]$Risk = "MED",
    [string]$NextAction = "",
    [ValidateSet("AUSSTEHEND", "MANUELL_FREIGEGEBEN", "ABGELEHNT")]
    [string]$Approval = "AUSSTEHEND",
    [switch]$RequireHumanApproval
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$queuePath = Join-Path $root "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine/REVIEW_QUEUE_CONTROLLED_PUBLISH_DE.md"
$eventPath = Join-Path $root "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine/REVIEW_QUEUE_EVENTS_DE.md"
$approvedFlag = Join-Path $root "REVENUE_APPROVED"

if (-not (Test-Path $queuePath)) {
    throw "Queue-Datei fehlt: $queuePath"
}

if ($RequireHumanApproval -and $Status -eq "APPROVED_FOR_UPLOAD_PREP" -and -not (Test-Path $approvedFlag)) {
    throw "Freigabe abgelehnt: Fuer APPROVED_FOR_UPLOAD_PREP fehlt REVENUE_APPROVED."
}

$lines = Get-Content $queuePath
$updated = $false

for ($i = 0; $i -lt $lines.Count; $i++) {
    $line = $lines[$i]
    if ($line -match "^\|\s*$([regex]::Escape($Id))\s*\|") {
        $parts = $line.Split("|")
        if ($parts.Count -lt 8) {
            throw "Queue-Zeile fuer $Id hat unerwartetes Format."
        }
        $title = $parts[2].Trim()
        if ([string]::IsNullOrWhiteSpace($NextAction)) {
            $NextAction = $parts[5].Trim()
        }
        $newLine = "| $Id | $title | $Status | $Risk | $NextAction | $Approval |"
        $lines[$i] = $newLine
        $updated = $true
        break
    }
}

if (-not $updated) {
    throw "Queue-ID nicht gefunden: $Id"
}

Set-Content -Path $queuePath -Value $lines -Encoding UTF8

if (-not (Test-Path $eventPath)) {
    @(
        "# Review Queue Events (DE)",
        "",
        "| Zeit | ID | Neuer Status | Risiko | Freigabe | Naechste Aktion |",
        "|---|---|---|---|---|---|"
    ) | Set-Content -Path $eventPath -Encoding UTF8
}

$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$eventLine = "| $ts | $Id | $Status | $Risk | $Approval | $NextAction |"
Add-Content -Path $eventPath -Value $eventLine -Encoding UTF8

Write-Host "Queue aktualisiert: $Id -> $Status"
Write-Host "Event protokolliert: $eventPath"
