# Quality Check Script for Local Development
# Runs Tests and Type Checking

Write-Host "Starting Quality Check..." -ForegroundColor Cyan

# 0. Run Setup Check (Environment & Dependencies)
Write-Host "[1/3] Running Setup Check..." -ForegroundColor Yellow
python src/setup_check.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "Setup Check Failed!" -ForegroundColor Red
    exit 1
}
else {
    Write-Host "Setup Check Passed!" -ForegroundColor Green
}

# 1. Run Tests
Write-Host "`n[2/3] Running Tests..." -ForegroundColor Yellow
pytest tests/
if ($LASTEXITCODE -ne 0) {
    Write-Host "Tests Failed!" -ForegroundColor Red
    exit 1
}
else {
    Write-Host "Tests Passed!" -ForegroundColor Green
}

# 2. Run MyPy (Type Check)
Write-Host "`n[3/3] Running Type Check..." -ForegroundColor Yellow
# Using --ignore-missing-imports as a baseline; can be stricter later
python -m mypy src/ --ignore-missing-imports
if ($LASTEXITCODE -ne 0) {
    Write-Host "Type Check Failed!" -ForegroundColor Red
    exit 1
}
else {
    Write-Host "Type Check Passed!" -ForegroundColor Green
}

Write-Host "`n[DONE] Quality Check Complete: ALL GREEN" -ForegroundColor Green
exit 0
