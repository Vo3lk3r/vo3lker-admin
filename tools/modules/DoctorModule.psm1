
function Invoke-Vo3lkrDoctor {
    param($RepoRoot, $FolderSpec, $ScanLargeFiles, $LargeFileThresholdMB)

    $doctorScript = Join-Path $RepoRoot "tools\doctor.ps1"
    $outputDir = Join-Path $RepoRoot "output"

    if (Test-Path $doctorScript) {
        Write-Host "Invoking Doctor script: $doctorScript" -ForegroundColor Cyan
        & pwsh -File $doctorScript -Roots @($RepoRoot) -OutputDir $outputDir

        # Adapt output for project conventions
        $reportJson = Join-Path $outputDir "report.json"
        $summaryJson = Join-Path $outputDir "DOCTOR_SUMMARY.json"

        if (Test-Path $reportJson) {
            Copy-Item -Path $reportJson -Destination $summaryJson -Force
        }
    } else {
        Write-Error "Doctor script not found at $doctorScript"
    }
}

Export-ModuleMember -Function *
