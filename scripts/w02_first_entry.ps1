# W02 First Scheduled Run Entry Script
# Run this tomorrow morning (~9 AM CET) after first scheduled nightly run completes

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Write-Host "=== W02 First Scheduled Run Validation ===" -ForegroundColor Cyan

# Step 1: Find first scheduled run
Write-Host "`n[1/6] Finding first scheduled nightly run..." -ForegroundColor Yellow
$runJson = gh run list --workflow eval-nightly.yml --event schedule --limit 1 --json databaseId, status, conclusion, createdAt | ConvertFrom-Json

if ($runJson.Count -eq 0) {
  Write-Host "❌ No scheduled runs found yet. Wait until after 3:05 AM CET." -ForegroundColor Red
  exit 1
}

$runId = $runJson[0].databaseId
$status = $runJson[0].status
$conclusion = $runJson[0].conclusion
$createdAt = $runJson[0].createdAt

Write-Host "✓ Run ID: $runId" -ForegroundColor Green
Write-Host "  Status: $status"
Write-Host "  Conclusion: $conclusion"
Write-Host "  Created: $createdAt"

if ($status -ne "completed") {
  Write-Host "⏳ Run still in progress. Wait and re-run this script." -ForegroundColor Yellow
  exit 0
}

if ($conclusion -ne "success") {
  Write-Host "⚠️  Run concluded with: $conclusion" -ForegroundColor Yellow
}

# Step 2: Download artifacts
Write-Host "`n[2/6] Downloading artifacts..." -ForegroundColor Yellow
$artifactDir = "docs\_local\nightly_artifacts\first_scheduled_run"
if (Test-Path $artifactDir) {
  Remove-Item -Path $artifactDir -Recurse -Force
}
New-Item -ItemType Directory -Path $artifactDir -Force | Out-Null

try {
  gh run download $runId -D $artifactDir
  Write-Host "✓ Artifacts downloaded to $artifactDir" -ForegroundColor Green
}
catch {
  Write-Host "⚠️  Could not download artifacts: $_" -ForegroundColor Yellow
  Write-Host "Continuing with manual checks..." -ForegroundColor Yellow
}

# Step 3: Extract metrics
Write-Host "`n[3/6] Extracting metrics..." -ForegroundColor Yellow
$summaryPath = Get-ChildItem $artifactDir -Recurse -Filter evaluation_summary.json -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName

if (-not $summaryPath) {
  Write-Host "❌ evaluation_summary.json not found in artifacts." -ForegroundColor Red
  Write-Host "Check artifacts manually at: $artifactDir" -ForegroundColor Yellow
  exit 1
}

$summary = Get-Content $summaryPath -Raw | ConvertFrom-Json
Write-Host "✓ Metrics loaded from: $summaryPath" -ForegroundColor Green

# Step 4: Calculate metrics
Write-Host "`n[4/6] Calculating fail count..." -ForegroundColor Yellow
$failCount = 0
foreach ($metricName in $summary.metrics.PSObject.Properties.Name) {
  $metric = $summary.metrics.$metricName
  $failCount += [int]($metric.fail ?? 0)
}

$semanticMode = $summary.semantic_mode ?? "fallback"
$datasetType = $summary.dataset_type ?? "artifactless"
$passRate = [double]($summary.overall_pass_rate ?? 0.0)
$passRatePct = "{0:P1}" -f ($passRate / 100.0)
$dataIntSkip = [int]($summary.metrics.data_integrity.skipped ?? 0)
$dataIntCount = [int]($summary.metrics.data_integrity.counted ?? 0)
$datasetCount = [int]($summary.dataset_count ?? 0)

Write-Host "✓ Semantic Mode: $semanticMode" -ForegroundColor Green
Write-Host "✓ Dataset Type: $datasetType" -ForegroundColor Green
Write-Host "✓ Pass Rate: $passRatePct" -ForegroundColor Green
Write-Host "✓ Fail Count: $failCount" -ForegroundColor Green
Write-Host "✓ Data Integrity: skip:$dataIntSkip, count:$dataIntCount" -ForegroundColor Green
Write-Host "✓ Dataset Count: $datasetCount" -ForegroundColor Green

# Step 5: Format metric line
Write-Host "`n[5/6] Formatted metric line for checklist:" -ForegroundColor Yellow
$date = Get-Date -Format "yyyy-MM-dd"
$metricLine = "| $date | $runId | $semanticMode | $datasetType | $passRatePct | $failCount | ? | ? | skip:$dataIntSkip,count:$dataIntCount | $datasetCount | First scheduled run ✅ |"
Write-Host $metricLine -ForegroundColor Cyan

# Step 6: Check trend issue
Write-Host "`n[6/6] Checking for trend issue..." -ForegroundColor Yellow
$trendIssueJson = gh issue list --label nightly-trend --limit 1 --json number, title, createdAt | ConvertFrom-Json

if ($trendIssueJson.Count -eq 0) {
  Write-Host "⚠️  No trend issue found with label 'nightly-trend'." -ForegroundColor Yellow
  Write-Host "This may be expected if it's the first run. Check workflow logs." -ForegroundColor Yellow
}
else {
  $issueNum = $trendIssueJson[0].number
  $issueTitle = $trendIssueJson[0].title
  $issueCreated = $trendIssueJson[0].createdAt
  Write-Host "✓ Trend issue found: #$issueNum" -ForegroundColor Green
  Write-Host "  Title: $issueTitle"
  Write-Host "  Created: $issueCreated"
}

# Summary
Write-Host "`n=== Summary ===" -ForegroundColor Cyan
Write-Host "✅ First scheduled run validated: $runId"
Write-Host "✅ Metrics extracted and formatted"
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Copy metric line above to docs\plans\NEXT_WEEK_CHECKLIST.md"
Write-Host "2. Verify trend issue was created (or check workflow logs)"
Write-Host "3. Continue daily routine starting Monday (Jan 13)"
Write-Host ""
Write-Host "Metric line (copy this):" -ForegroundColor Cyan
Write-Host $metricLine
