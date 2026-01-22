# Phase 3 Prototype: Parallel Agent Execution
# Demonstrates running Compliance and Content Build agents concurrently using PowerShell 7+ features.

param(
    [string]$RepoRoot = $PWD
)

$ErrorActionPreference = 'Stop'

# 1. Setup Environment
Write-Host "--- [PHASE 3] Setup Prototype Environment ---" -ForegroundColor Cyan

$protoDir = Join-Path $RepoRoot "output\phase3_proto"
if (Test-Path $protoDir) { Remove-Item $protoDir -Recurse -Force }
New-Item -ItemType Directory -Path $protoDir -Force | Out-Null

# Mock SSOT for parallelism safety during test
$ssotSource = Join-Path $RepoRoot "01_SYSTEM"
$ssotTargetA = Join-Path $protoDir "SSOT_A" # For Compliance
$ssotTargetB = Join-Path $protoDir "SSOT_B" # For Content Build

# Copy SSOT (lightweight copy or just registers/schemas)
# We need registers for content_build
Write-Host "Creating isolated SSOT environments..."
Copy-Item -Path $ssotSource -Destination $ssotTargetA -Recurse
Copy-Item -Path $ssotSource -Destination $ssotTargetB -Recurse

# Create dummy content queue if needed for Content Build
$queuePath = Join-Path $ssotTargetB "registers\content_queue.csv"
# Always overwrite for test reliability
New-Item -ItemType File -Path $queuePath -Force | Out-Null
[System.IO.File]::WriteAllText($queuePath, "id,title,status,format,platform`nTEST-001,Parallel Test,new,text,twitter")

Write-Host "Debug Content Queue:"
Get-Content $queuePath | Write-Host

# Create dummy daily digest for Compliance
$dailyDir = Join-Path $protoDir "daily\2026-01-01"
New-Item -ItemType Directory -Path $dailyDir -Force | Out-Null
Set-Content -Path (Join-Path $dailyDir "DAILY_DIGEST.md") -Value "### Activity`n- No activity"

# 2. Define Tasks
$tasks = @(
    @{
        Name   = "Compliance Agent"
        Script = {
            param($root, $ssot, $out)
            $py = "$root\.venv\Scripts\python.exe"
            $cmd = "$root\src\compliance_snapshot.py"
            Write-Host "[Compliance] Starting..."
            & $py $cmd --from 2026-01-01 --to 2026-01-01 --ssot-root $ssot --out $out
            Write-Host "[Compliance] Done."
        }
        Args   = @($RepoRoot, $ssotTargetA, (Join-Path $protoDir "compliance_out"))
    },
    @{
        Name   = "Content Agent"
        Script = {
            param($root, $ssot, $out)
            $py = "$root\.venv\Scripts\python.exe"
            $cmd = "$root\src\content_build.py"
            Write-Host "[Content] Starting..."
            & $py $cmd --ssot-root $ssot --out $out --next
            Write-Host "[Content] Done."
        }
        Args   = @($RepoRoot, $ssotTargetB, (Join-Path $protoDir "content_out"))
    }
)

# 3. Execute in Parallel
Write-Host "--- [PHASE 3] Starting Parallel Execution ---" -ForegroundColor Cyan
$sw = [System.Diagnostics.Stopwatch]::StartNew()

$tasks | ForEach-Object -Parallel {
    $t = $_
    Invoke-Command -ScriptBlock $t.Script -ArgumentList $t.Args
} -ThrottleLimit 4

$sw.Stop()
Write-Host ("--- [PHASE 3] Execution Completed in {0}ms ---" -f $sw.ElapsedMilliseconds) -ForegroundColor Green

# 4. Verification
Write-Host "--- [PHASE 3] Verification ---" -ForegroundColor Cyan

$compOut = Join-Path $protoDir "compliance_out"
$contOut = Join-Path $protoDir "content_out"

if (Test-Path $compOut) {
    $files = Get-ChildItem $compOut -Recurse | Measure-Object
    Write-Host ("Compliance Output: {0} files generated at {1}" -f $files.Count, $compOut) -ForegroundColor Green
}
else {
    Write-Error "Compliance Output missing!"
}

if (Test-Path $contOut) {
    $files = Get-ChildItem $contOut -Recurse | Measure-Object
    Write-Host ("Content Output: {0} files generated at {1}" -f $files.Count, $contOut) -ForegroundColor Green
}
else {
    Write-Error "Content Output missing!"
}

Write-Host "Phase 3 Prototype Successful."
