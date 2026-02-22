param(
    [string]$SummaryFile = "logs\ops_summary_latest.json"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path $SummaryFile)) {
    Write-Output "[OPS] FEHLER | Datei nicht gefunden: $SummaryFile"
    exit 2
}

try {
    $ops = Get-Content -Raw $SummaryFile | ConvertFrom-Json
} catch {
    Write-Output "[OPS] FEHLER | JSON unlesbar: $SummaryFile"
    exit 2
}

$ts = if ($ops.generated_at) { "$($ops.generated_at)" } else { "-" }
$overall = if ($ops.overall) { "$($ops.overall)" } else { "UNKNOWN" }
$gate = if ($ops.verify -and $ops.verify.overall_gate) { "$($ops.verify.overall_gate)" } else { "UNKNOWN" }
$unexpected = if ($ops.verify -and $null -ne $ops.verify.unexpected_failed_steps) { "$($ops.verify.unexpected_failed_steps)" } else { "-" }
$scheduler = if ($ops.task_check -and $null -ne $ops.task_check.scheduler_healthy) {
    if ($ops.task_check.scheduler_healthy) { "OK" } else { "DOWN" }
} else {
    "UNKNOWN"
}
$delta = if ($ops.verify -and $null -ne $ops.verify.timestamp_delta_seconds) {
    "$($ops.verify.timestamp_delta_seconds)s"
} else {
    "-"
}

$line = "[OPS] {0} | overall={1} | gate={2} | scheduler={3} | unexpected={4} | verify_delta={5}" -f $ts, $overall, $gate, $scheduler, $unexpected, $delta
Write-Output $line

if ($overall -eq "GRUEN" -and $gate -eq "PASS") {
    exit 0
}
exit 1
