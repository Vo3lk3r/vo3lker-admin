[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [ValidateSet('audit', 'bootstrap', 'paths', 'help')]
  [string]$Command = 'help',

  [switch]$Overwrite
)

$ErrorActionPreference = 'Stop'

$folderSpecPath = Join-Path $PSScriptRoot 'vo3lkr_folders.ps1'
try {
  . $folderSpecPath
  $FolderSpec = Get-Vo3lkrFolderSpec
}
catch {
  throw "Failed to load folder spec: $folderSpecPath. Error: $($_.Exception.Message)"
}

function Get-RepoRoot {
  param(
    [Parameter(Mandatory = $true)][string]$ScriptRoot
  )

  $scriptRootResolved = (Resolve-Path -LiteralPath $ScriptRoot).Path

  try {
    $gitRoot = (& git -C $scriptRootResolved rev-parse --show-toplevel 2>$null)
    if ($LASTEXITCODE -eq 0 -and $gitRoot) {
      return (Resolve-Path -LiteralPath $gitRoot.Trim()).Path
    }
  }
  catch {
    # ignore; fallback below
  }

  return $scriptRootResolved
}

function Try-Detect-Vo3lkrRoot {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  # Expected repo location: <Vo3lk3r>\02_PROJECTS\vo3lkr-setup-check
  $projectsDir = Split-Path -Parent $RepoRoot
  if ((Split-Path -Leaf $projectsDir) -ine '02_PROJECTS') {
    return $null
  }

  $candidate = Split-Path -Parent $projectsDir
  if (-not $candidate) {
    return $null
  }

  return (Resolve-Path -LiteralPath $candidate).Path
}

function Assert-Vo3lkrRootOrExplain {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$DetectedVo3lkrRoot
  )

  if ($DetectedVo3lkrRoot) {
    return
  }

  Write-Host "[WARN] Repo is not under '<Vo3lk3r>\\02_PROJECTS\\...'." -ForegroundColor Yellow
  Write-Host "[INFO] Using a local output root instead:" -ForegroundColor Yellow
  Write-Host "       $(Join-Path $RepoRoot 'Vo3lk3r')" -ForegroundColor Yellow
}

function New-DirectoryIfMissing {
  param(
    [Parameter(Mandatory = $true)][string]$Path
  )

  if (-not (Test-Path -LiteralPath $Path)) {
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
  }
}

function Write-TextFileWithBackup {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Content,
    [switch]$Overwrite
  )

  $dir = Split-Path -Parent $Path
  New-DirectoryIfMissing -Path $dir

  if (Test-Path -LiteralPath $Path) {
    if (-not $Overwrite) {
      Write-Host "[SKIP] Exists: $Path (use -Overwrite to replace)" -ForegroundColor Yellow
      return
    }

    $stamp = Get-Date -Format 'yyyy-MM-dd_HHmmss'
    $backupPath = "$Path.bak.$stamp"
    Copy-Item -LiteralPath $Path -Destination $backupPath -Force
    Write-Host "[BACKUP] $backupPath" -ForegroundColor DarkGray
  }

  # pwsh: utf8 is UTF-8 without BOM
  Set-Content -LiteralPath $Path -Value $Content -Encoding utf8
  Write-Host "[WRITE] $Path" -ForegroundColor Green
}

function Write-TextFile {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Content,
    [switch]$Overwrite
  )

  $dir = Split-Path -Parent $Path
  New-DirectoryIfMissing -Path $dir

  if (Test-Path -LiteralPath $Path) {
    if (-not $Overwrite) {
      Write-Host "[SKIP] Exists: $Path (use -Overwrite to replace)" -ForegroundColor Yellow
      return
    }
  }

  Set-Content -LiteralPath $Path -Value $Content -Encoding utf8
  Write-Host "[WRITE] $Path" -ForegroundColor Green
}

function Get-RegisterSchemaJson {
  param(
    [Parameter(Mandatory = $true)][string]$RegisterName,
    [Parameter(Mandatory = $true)][string[]]$Columns
  )

  $props = @{}
  foreach ($c in $Columns) {
    $col = $c.Trim()
    if (-not $col) { continue }

    if ($col -match '(_at)$' -or $col -in @('opened_at', 'created_at')) {
      $props[$col] = @{ type = 'string'; format = 'date-time' }
    }
    elseif ($col -eq 'price') {
      $props[$col] = @{ type = 'number' }
    }
    else {
      $props[$col] = @{ type = 'string' }
    }
  }

  $schemaObj = @{
    '$schema'            = 'http://json-schema.org/draft-07/schema#'
    title                = "Vo3lk3r register: $RegisterName"
    type                 = 'object'
    properties           = $props
    required             = @($Columns)
    additionalProperties = $false
  }

  return ($schemaObj | ConvertTo-Json -Depth 20)
}

function Get-DocContent {
  param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot
  )

  $generatedAt = (Get-Date).ToString('s')
  $rootHint = $Vo3lkrRoot

  function Set-TemplateTokens([string]$template) {
    return $template.Replace('{{GENERATED_AT}}', $generatedAt).Replace('{{ROOT}}', $rootHint)
  }

  switch ($Name) {
    'BASE_SYSTEM.md' {
      $tpl = @'
# Vo3lk3r — BASE SYSTEM (Plans & Goals)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## 1) Mission (North Star)
Build a stable, auditable system that turns attention into assets:
- publish value consistently
- capture leads
- convert into products/services
- measure everything (KPI-first)

## 2) Operating Rules (Non-negotiable)
- One main objective at a time.
- Weekly review cadence; daily execution.
- Everything must be trackable: task -> output -> KPI.
- Automation before hiring; templates before customization.

## 3) Folder Structure (foundation)
Target top-level layout under `Vo3lk3r/`:
- `01_SYSTEM/` (governance, plans, KPIs, workflows)
    - `base/` (this folder)
    - `legal/` (contracts, disclaimers, compliance notes)
    - `kpi/` (exports, snapshots)
    - `workflows/` (runbooks)
    - `monetization/` (offer + funnel docs)
- `02_PROJECTS/` (code, experiments, product builds)

Notes:
- `02_PROJECTS/` remains the build zone.
- `01_SYSTEM/` remains the control zone.

## 4) Master Goals (12-month)
- Audience: build reliable distribution (email + platform reach).
- Products: 3 SKUs live (1 PDF, 1 template pack, 1 service/productized offering).
- Revenue: diversified pipeline (Affiliate + Shopify + PDF products).
- Operations: repeatable weekly cycle; fully documented.

## 5) Priorities (what wins)
1) Distribution (content + email)
2) Conversion assets (landing pages + lead magnets)
3) Product fulfillment (PDF pipeline + templates)
4) Optimization (KPI loops + automation)

## 6) Governance (what gets reviewed)
Weekly (30 min):
- KPI snapshot (see KPI.md)
- backlog grooming (see tasks_backlog.md)
- ship list (what shipped)
- next 7-day plan

Daily (10 min):
- 1 output shipped OR 1 blocker removed.

'@
      return Set-TemplateTokens $tpl
    }
    'ROADMAP.md' {
      $tpl = @'
# Vo3lk3r — 30/90/180-Day Roadmap

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## 30 Days (Stabilize)
Goal: one reliable loop from idea -> publish -> capture -> track.

Deliverables:
- Base docs created (this folder)
- KPI definitions + weekly snapshot routine
- Lead capture: 1 landing page + 1 lead magnet (PDF)
- Content engine: 2 posts/week + 1 newsletter/week
- Automation: audit + bootstrap commands working

Exit criteria:
- KPI baseline recorded weekly
- 1 lead magnet shipped
- 1 simple funnel live

## 90 Days (Monetize)
Goal: first repeatable revenue from 2 channels.

Deliverables:
- Affiliate pipeline: 10 offers tracked, 3 promoted consistently
- Shopify: store skeleton + 1 digital product listing live
- PDF product pipeline: templates + generation workflow
- Legal/admin tracker running (contracts, invoices, compliance)

Exit criteria:
- Revenue recorded weekly
- At least 2 pipeline sources producing conversions

## 180 Days (Scale)
Goal: scale what works, cut what doesn’t.

Deliverables:
- 3 product SKUs live (PDF, template pack, service)
- KPI dashboard shows trend improvements
- Automation reduces manual work (content scheduling, reporting)
- Quarterly review + reset process documented

Exit criteria:
- Consistent monthly output cadence
- Predictable funnel metrics (traffic -> leads -> sales)

'@
      return Set-TemplateTokens $tpl
    }
    'KPI.md' {
      $tpl = @'
# Vo3lk3r — KPI Dashboard (Definitions + Targets)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## Core KPIs (weekly)
Track as a simple table in weekly notes or export to `01_SYSTEM/kpi/`.

### Distribution
- `posts_shipped`: count/week (target: 2)
- `newsletter_shipped`: count/week (target: 1)
- `reach_total`: total views/impressions/week

### Audience
- `email_subscribers`: total + net change/week
- `email_open_rate`: %
- `email_click_rate`: %

### Conversion
- `landing_visits`: /week
- `leads`: /week
- `lead_conversion_rate`: leads / visits

### Monetization
- `revenue_total`: /week
- `affiliate_revenue`: /week
- `shopify_revenue`: /week
- `pdf_product_revenue`: /week
- `conversion_rate_sales`: sales / visits

### Operations
- `hours_deep_work`: /week
- `automation_minutes_saved`: /week (estimate)
- `cycle_time_publish`: idea -> publish (days)

## Targets (first 90 days)
- Leads: 5–20/week (ramp)
- Revenue: first consistent weekly revenue (any amount)
- Output: 3 ships/week minimum (content + product work)

## KPI Snapshot Template
Date: YYYY-MM-DD
- posts_shipped:
- newsletter_shipped:
- email_subscribers:
- landing_visits:
- leads:
- revenue_total:
- affiliate_revenue:
- shopify_revenue:
- pdf_product_revenue:
- hours_deep_work:
Notes:
- Wins:
- Blockers:
- Next actions:

'@
      return Set-TemplateTokens $tpl
    }
    'WORKFLOWS.md' {
      $tpl = @'
# Vo3lk3r — Workflows (Runbooks + Automation)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## 1) Audit Workflow (existing)
Purpose: validate machine + tools + required folders.

Command:
- `pwsh ./vo3lkr.ps1 audit`

Expected:
- tool versions printed
- folder check printed
- extension check printed

## 2) Bootstrap Workflow (new)
Purpose: generate the Plans & Goals foundation under `01_SYSTEM/base/`.

Command:
- `pwsh ./vo3lkr.ps1 bootstrap -Overwrite`

Outputs (written to `01_SYSTEM/base/`):
- BASE_SYSTEM.md
- ROADMAP.md
- WORKFLOWS.md
- KPI.md
- tasks_backlog.md

## 3) Monetization Pipelines (operational)
### Affiliate
- Weekly: pick 1 offer to promote + 1 supporting content piece
- Track: clicks, conversions, revenue per offer
- Asset checklist: short link + disclosure + landing page

### Shopify (digital)
- Store skeleton: policies, product template, checkout test
- Product loop: draft -> assets -> listing -> launch -> iterate

### PDF Products
- Template-based PDFs (ReportLab) as deliverables
- Workflow: template JSON -> generate -> QA -> publish

## 4) Legal/Admin Tracker (minimal)
Track in `tasks_backlog.md` until a dedicated tool exists.

Checklist items:
- affiliate disclosure on pages/emails
- invoice & receipt archive location
- product terms / refund policy

## 5) Automation Workflows (rules)
- Automate repeat tasks first (reporting, checks, document generation)
- Prefer one-click VS Code tasks where possible
- Keep outputs versioned or timestamped

'@
      return Set-TemplateTokens $tpl
    }
    'tasks_backlog.md' {
      $tpl = @'
# Vo3lk3r — Tasks Backlog (Single Source)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## Now (next 7 days)
- [ ] Run `pwsh ./vo3lkr.ps1 audit` and fix missing tools/folders
- [ ] Ship 1 lead magnet (PDF) + landing page draft
- [ ] Create KPI snapshot for this week (see KPI.md)
- [ ] Decide 1 affiliate offer + create disclosure snippet

## Next (30 days)
- [ ] Publish cadence: 2 posts/week + 1 newsletter/week
- [ ] Set up Shopify skeleton (policies + digital product placeholder)
- [ ] Define 3 product ideas + pick 1 to build first
- [ ] Add weekly KPI export to `01_SYSTEM/kpi/` (manual is fine)

## 90-day build-out
- [ ] Launch 1 PDF product on Shopify
- [ ] Create affiliate tracking sheet + weekly review ritual
- [ ] Improve automation: one-click tasks for generation + checks

## Parking Lot
- [ ] Add a lightweight dashboard generator (optional)
- [ ] Add templates for legal/admin checklists

'@
      return Set-TemplateTokens $tpl
    }
    default {
      throw "Unknown doc name: $Name"
    }
  }
}

function Invoke-Audit {
  param(
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot,
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $auditScript = Join-Path $PSScriptRoot 'check.ps1'
  if (-not (Test-Path -LiteralPath $auditScript)) {
    throw "Audit script not found: $auditScript"
  }

  Write-Host "=== VO3LK3R AUDIT ===" -ForegroundColor Cyan
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $auditScript

  # System foundation checks (created by bootstrap)
  Write-Host "`n--- System Foundation Check ---" -ForegroundColor Cyan

  foreach ($name in $FolderSpec.RootFolders) {
    $p = Join-Path $Vo3lkrRoot $name
    if (Test-Path -LiteralPath $p) {
      Write-Host "[OK] $p" -ForegroundColor Green
    }
    else {
      Write-Host "[MISSING] $p" -ForegroundColor Yellow
    }
  }

  foreach ($rel in $FolderSpec.SystemSubfolders) {
    $p = Join-Path $Vo3lkrRoot $rel
    if (Test-Path -LiteralPath $p) {
      Write-Host "[OK] $p" -ForegroundColor Green
    }
    else {
      Write-Host "[MISSING] $p (run: $($FolderSpec.BootstrapHint))" -ForegroundColor Yellow
    }
  }

  $baseDir = Join-Path $Vo3lkrRoot '01_SYSTEM\base'
  foreach ($doc in $FolderSpec.BaseDocs) {
    $p = Join-Path $baseDir $doc
    if (Test-Path -LiteralPath $p) {
      Write-Host "[OK] $p" -ForegroundColor Green
    }
    else {
      Write-Host "[MISSING] $p (run: $($FolderSpec.BootstrapHint))" -ForegroundColor Yellow
    }
  }

  Write-Host "`n--- SSOT / Registers ---" -ForegroundColor Cyan
  $ssotRoot = Join-Path $RepoRoot '01_SYSTEM'
  $registersDir = Join-Path $ssotRoot 'registers'
  $schemasDir = Join-Path $ssotRoot 'schemas'

  $errors = New-Object System.Collections.Generic.List[string]

  if (-not (Test-Path -LiteralPath $registersDir)) {
    $errors.Add("Missing registers directory: $registersDir (run: $($FolderSpec.BootstrapHint))")
  }
  if (-not (Test-Path -LiteralPath $schemasDir)) {
    $errors.Add("Missing schemas directory: $schemasDir (run: $($FolderSpec.BootstrapHint))")
  }

  foreach ($reg in $FolderSpec.Registers) {
    $csvPath = Join-Path $registersDir ("{0}.csv" -f $reg.Name)
    $schemaPath = Join-Path $schemasDir ("{0}.schema.json" -f $reg.Name)

    if (-not (Test-Path -LiteralPath $csvPath)) {
      $errors.Add("Missing register CSV: $csvPath (run: $($FolderSpec.BootstrapHint))")
      continue
    }
    if (-not (Test-Path -LiteralPath $schemaPath)) {
      $errors.Add("Missing schema JSON: $schemaPath (run: $($FolderSpec.BootstrapHint))")
      continue
    }

    $header = ''
    try {
      $header = (Get-Content -LiteralPath $csvPath -TotalCount 1 -ErrorAction Stop) -join ''
      $header = $header.Trim()
    }
    catch {
      $header = ''
    }

    if (-not $header) {
      $errors.Add("Invalid CSV header (empty): $csvPath (expected at least the required columns)")
      continue
    }

    $headerCols = @($header -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if (-not $headerCols -or $headerCols.Count -eq 0) {
      $errors.Add("Invalid CSV header (no columns): $csvPath")
      continue
    }

    $schema = $null
    try {
      $schema = (Get-Content -LiteralPath $schemaPath -Raw -ErrorAction Stop | ConvertFrom-Json)
    }
    catch {
      $errors.Add("Invalid schema JSON (cannot parse): $schemaPath")
      continue
    }

    $required = @()
    try {
      if ($schema.required) {
        $required = @($schema.required | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      }
    }
    catch {
      $required = @()
    }

    if (-not $required -or $required.Count -eq 0) {
      $errors.Add("Schema has no required fields: $schemaPath")
      continue
    }

    $missing = @($required | Where-Object { $headerCols -notcontains $_ })
    $extra = @($headerCols | Where-Object { $required -notcontains $_ })

    if ($missing.Count -gt 0 -or $extra.Count -gt 0) {
      $msg = "Header/schema mismatch for '$($reg.Name)': $csvPath <-> $schemaPath"
      if ($missing.Count -gt 0) { $msg += " | missing: $($missing -join ', ')" }
      if ($extra.Count -gt 0) { $msg += " | extra: $($extra -join ', ')" }
      $errors.Add($msg)
      continue
    }

    Write-Host "[OK] $($reg.Name) -> header matches schema required fields" -ForegroundColor Green
  }

  if ($errors.Count -gt 0) {
    foreach ($e in $errors) {
      Write-Host "[FAIL] $e" -ForegroundColor Red
    }
    throw "SSOT / Registers validation failed. Run: $($FolderSpec.BootstrapHint)"
  }
}

function Invoke-Bootstrap {
  param(
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot,
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [switch]$Overwrite
  )

  foreach ($name in $FolderSpec.RootFolders) {
    New-DirectoryIfMissing -Path (Join-Path $Vo3lkrRoot $name)
  }

  foreach ($rel in $FolderSpec.SystemSubfolders) {
    New-DirectoryIfMissing -Path (Join-Path $Vo3lkrRoot $rel)
  }

  $baseDir = Join-Path $Vo3lkrRoot '01_SYSTEM\base'

  foreach ($doc in $FolderSpec.BaseDocs) {
    $path = Join-Path $baseDir $doc
    $content = Get-DocContent -Name $doc -Vo3lkrRoot $Vo3lkrRoot
    Write-TextFileWithBackup -Path $path -Content $content -Overwrite:$Overwrite
  }

  # Registry layer: registers + schemas
  $registersDirGlobal = Join-Path $Vo3lkrRoot '01_SYSTEM\registers'
  $schemasDirGlobal = Join-Path $Vo3lkrRoot '01_SYSTEM\schemas'
  New-DirectoryIfMissing -Path $registersDirGlobal
  New-DirectoryIfMissing -Path $schemasDirGlobal

  # Tracked SSOT layer inside this repo (single source of truth)
  $registersDirRepo = Join-Path $RepoRoot '01_SYSTEM\registers'
  $schemasDirRepo = Join-Path $RepoRoot '01_SYSTEM\schemas'
  New-DirectoryIfMissing -Path $registersDirRepo
  New-DirectoryIfMissing -Path $schemasDirRepo

  foreach ($reg in $FolderSpec.Registers) {
    $cols = @($reg.Header -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $csvContent = ($reg.Header + "`n")
    $schemaJson = (Get-RegisterSchemaJson -RegisterName $reg.Name -Columns $cols)

    # Global Vo3lk3r root (existing behavior)
    $csvPathGlobal = Join-Path $registersDirGlobal ("{0}.csv" -f $reg.Name)
    $schemaPathGlobal = Join-Path $schemasDirGlobal ("{0}.schema.json" -f $reg.Name)
    Write-TextFileWithBackup -Path $csvPathGlobal -Content $csvContent -Overwrite:$Overwrite
    Write-TextFileWithBackup -Path $schemaPathGlobal -Content ($schemaJson + "`n") -Overwrite:$Overwrite

    # Repo-tracked SSOT (no backups to avoid dirty working tree)
    $csvPathRepo = Join-Path $registersDirRepo ("{0}.csv" -f $reg.Name)
    $schemaPathRepo = Join-Path $schemasDirRepo ("{0}.schema.json" -f $reg.Name)
    Write-TextFile -Path $csvPathRepo -Content $csvContent -Overwrite:$Overwrite
    Write-TextFile -Path $schemaPathRepo -Content ($schemaJson + "`n") -Overwrite:$Overwrite
  }

  Write-Host "\nBootstrap complete." -ForegroundColor Cyan
  Write-Host "Base docs: $baseDir" -ForegroundColor Cyan
}

$RepoRoot = Get-RepoRoot -ScriptRoot $PSScriptRoot
$DetectedVo3lkrRoot = Try-Detect-Vo3lkrRoot -RepoRoot $RepoRoot
Assert-Vo3lkrRootOrExplain -RepoRoot $RepoRoot -DetectedVo3lkrRoot $DetectedVo3lkrRoot

$Vo3lkrRoot = if ($DetectedVo3lkrRoot) {
  $DetectedVo3lkrRoot
}
else {
  [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'Vo3lk3r'))
}

switch ($Command) {
  'audit' { Invoke-Audit -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot }
  'bootstrap' { Invoke-Bootstrap -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot -Overwrite:$Overwrite }
  'paths' {
    Write-Host "=== VO3LK3R PATHS ===" -ForegroundColor Cyan
    Write-Host "RepoRoot:   $RepoRoot" -ForegroundColor Cyan
    Write-Host "Detected:   $($DetectedVo3lkrRoot ?? '<none>')" -ForegroundColor Cyan
    Write-Host "Vo3lkrRoot: $Vo3lkrRoot" -ForegroundColor Cyan

    if ($DetectedVo3lkrRoot) {
      Write-Host "Mode:       detected <Vo3lk3r> root (repo under 02_PROJECTS)" -ForegroundColor Green
    }
    else {
      Write-Host "Mode:       fallback (local Vo3lk3r folder)" -ForegroundColor Yellow
    }
  }
  'help' {
    Write-Host "vo3lkr.ps1" -ForegroundColor Cyan
    Write-Host "Usage:" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 audit" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 bootstrap [-Overwrite]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 paths" -ForegroundColor Cyan
  }
}
