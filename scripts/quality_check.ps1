# Quality Check Script for Local Development
# Runs Tests and Type Checking

Write-Host "🚀 Starting Quality Check..." -ForegroundColor Cyan

# 1. Run Tests
Write-Host "`n🧪 Running Tests..." -ForegroundColor Yellow
$testResult = python -m pytest tests/
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Tests Failed!" -ForegroundColor Red
    exit 1
} else {
    Write-Host "✅ Tests Passed!" -ForegroundColor Green
}

# 2. Run MyPy (Type Check)
Write-Host "`ntyping Running Type Check..." -ForegroundColor Yellow
# Using --ignore-missing-imports as a baseline; can be stricter later
$typeResult = python -m mypy src/ --ignore-missing-imports
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Type Check Failed!" -ForegroundColor Red
    exit 1
} else {
    Write-Host "✅ Type Check Passed!" -ForegroundColor Green
}

Write-Host "`n🎉 Quality Check Complete: ALL GREEN" -ForegroundColor Green
exit 0
