param(
    [string]$Destination = "exports/VO3LK3R_EVIDENCE_PACK_$(Get-Date -Format 'yyyy-MM-dd').zip"
)

# 1. Create Export Directory
$ExportRoot = "exports/temp_evidence"
if (Test-Path $ExportRoot) { Remove-Item $ExportRoot -Recurse -Force }
New-Item -ItemType Directory -Path $ExportRoot -Force

# 2. Define Critical Evidence Assets
$Assets = @(
    "docs/evidence/manifest.json",
    "registers/audit_log.csv",
    "registers/risk_register.md",
    "registers/changes.md",
    "compliance/templates/",
    "revenue/offer_catalog.yml",
    "revenue/kpi_schema.yml",
    "ops/runbook_start_stop.md",
    "ops/runbook_backup_restore.md"
)

# 3. Copy Assets
foreach ($Asset in $Assets) {
    if (Test-Path $Asset) {
        $DestPath = Join-Path $ExportRoot (Split-Path $Asset -Parent)
        if (-not (Test-Path $DestPath)) { New-Item -ItemType Directory -Path $DestPath -Force }
        Copy-Item -Path $Asset -Destination $DestPath -Recurse -Force
        Write-Host "Exporting: $Asset" -ForegroundColor Cyan
    }
}

# 4. Generate current report to include in pack
python reports/monthly_report_gen.py
Copy-Item -Path "reports/monthly/*.md" -Destination $ExportRoot -Force

# 5. Compress
if (-not (Test-Path (Split-Path $Destination))) { New-Item -ItemType Directory -Path (Split-Path $Destination) -Force }
Compress-Archive -Path "$ExportRoot\*" -DestinationPath $Destination -Force

# 6. Cleanup
Remove-Item $ExportRoot -Recurse -Force

Write-Host "`nEvidence Pack created: $Destination" -ForegroundColor Green
