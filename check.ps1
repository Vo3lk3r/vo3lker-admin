# check.ps1
# Vo3lk3r Audit Wrapper Script

Write-Host "[CHECK] Starting setup validation..." -ForegroundColor Cyan

# Determine Python executable
$pythonExe = "python"
if (Test-Path -LiteralPath ".venv\Scripts\python.exe") {
    $pythonExe = ".venv\Scripts\python.exe"
}
elseif (Test-Path -LiteralPath ".venv\bin\python") {
    $pythonExe = ".venv\bin\python"
}

# Run the Python setup check
& $pythonExe src/setup_check.py
$exitCode = $LASTEXITCODE

if ($exitCode -eq 0) {
    Write-Host "[CHECK] Setup validation successful." -ForegroundColor Green
}
else {
    Write-Host "[CHECK] Setup validation failed with exit code $exitCode." -ForegroundColor Red
}

exit $exitCode
