param(
    [int]$DurationHours = 6,
    [string]$Mode = "Full"
)

$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$EndTime = (Get-Date).AddHours($DurationHours)
$LogFile = Join-Path $PSScriptRoot "autopilot_background.log"

Write-Host "Starting Autopilot background loop for $DurationHours hours (Mode: $Mode)"
Write-Host "Logging to: $LogFile"

"--- Autopilot Background Loop Started: $(Get-Date) ---" | Out-File $LogFile
"Duration: $DurationHours hours" | Out-File $LogFile -Append
"Mode: $Mode" | Out-File $LogFile -Append

while ((Get-Date) -lt $EndTime) {
    $Remaining = $EndTime - (Get-Date)
    $IterationStamp = (Get-Date).ToString('yyyyMMdd_HHmmss')
    $IterationLog = Join-Path "$RepoRoot\output\logs\autopilot" "run_$IterationStamp.log"

    "--- New Iteration Started: $(Get-Date) (Remaining: $($Remaining.ToString('hh\:mm\:ss'))) ---" | Out-File $LogFile -Append
    "Iteration Log: $IterationLog" | Out-File $LogFile -Append

    try {
        # Run the launcher and capture all output to both central and run-specific logs
        & "$RepoRoot\tools\autopilot_launcher.ps1" -Mode $Mode *>> $IterationLog
        Get-Content $IterationLog | Out-File $LogFile -Append
    }
    catch {
        "CRITICAL ERROR in iteration: $($_.Exception.Message)" | Out-File $LogFile -Append
    }

    "--- Iteration Finished: $(Get-Date) ---" | Out-File $LogFile -Append

    if ((Get-Date) -lt $EndTime) {
        "Waiting 10 minutes before next run..." | Out-File $LogFile -Append
        Start-Sleep -Seconds 600
    }
}

"--- Autopilot Background Loop Finished: $(Get-Date) ---" | Out-File $LogFile -Append
