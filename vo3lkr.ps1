[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('audit', 'bootstrap', 'help')]
    [string]$Command = 'help',

    [switch]$Overwrite
)

$ErrorActionPreference = 'Stop'

function Get-Vo3lkrRoot {
    $repoRoot = Resolve-Path -LiteralPath $PSScriptRoot

    # Expected repo location: <Vo3lk3r>\02_PROJECTS\vo3lkr-setup-check
    $candidate = Resolve-Path -LiteralPath (Join-Path $repoRoot '..\..')
    return $candidate
}

function Ensure-Directory([string]$Path) {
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
    Ensure-Directory -Path $dir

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

function Get-DocContent {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$Vo3lkrRoot
    )

    $generatedAt = (Get-Date).ToString('s')
    $rootHint = $Vo3lkrRoot

    function Apply-Tokens([string]$template) {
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
                        return Apply-Tokens $tpl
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
                        return Apply-Tokens $tpl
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
                        return Apply-Tokens $tpl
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
                        return Apply-Tokens $tpl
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
                        return Apply-Tokens $tpl
        }
        default {
            throw "Unknown doc name: $Name"
        }
    }
}

function Invoke-Audit {
    $auditScript = Join-Path $PSScriptRoot 'check.ps1'
    if (-not (Test-Path -LiteralPath $auditScript)) {
        throw "Audit script not found: $auditScript"
    }

    Write-Host "=== VO3LK3R AUDIT ===" -ForegroundColor Cyan
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $auditScript

    # System foundation checks (created by bootstrap)
    $vo3Root = Get-Vo3lkrRoot
    Write-Host "`n--- System Foundation Check ---" -ForegroundColor Cyan

    $requiredDirs = @(
        (Join-Path $vo3Root '01_SYSTEM\base'),
        (Join-Path $vo3Root '02_PROJECTS')
    )

    foreach ($d in $requiredDirs) {
        if (Test-Path -LiteralPath $d) {
            Write-Host "[OK] $d" -ForegroundColor Green
        } else {
            Write-Host "[MISSING] $d" -ForegroundColor Yellow
        }
    }

    $baseDir = Join-Path $vo3Root '01_SYSTEM\base'
    $requiredDocs = @('BASE_SYSTEM.md', 'ROADMAP.md', 'WORKFLOWS.md', 'KPI.md', 'tasks_backlog.md')
    foreach ($doc in $requiredDocs) {
        $p = Join-Path $baseDir $doc
        if (Test-Path -LiteralPath $p) {
            Write-Host "[OK] $p" -ForegroundColor Green
        } else {
            Write-Host "[MISSING] $p (run: pwsh ./vo3lkr.ps1 bootstrap -Overwrite)" -ForegroundColor Yellow
        }
    }
}

function Invoke-Bootstrap {
    param([switch]$Overwrite)

    $vo3Root = Get-Vo3lkrRoot

    $baseDir = Join-Path $vo3Root '01_SYSTEM\base'
    $projectsDir = Join-Path $vo3Root '02_PROJECTS'

    Ensure-Directory -Path $baseDir
    Ensure-Directory -Path $projectsDir

    # Optional: create subfolders inside system base for future expansion
    Ensure-Directory -Path (Join-Path $vo3Root '01_SYSTEM\workflows')
    Ensure-Directory -Path (Join-Path $vo3Root '01_SYSTEM\kpi')
    Ensure-Directory -Path (Join-Path $vo3Root '01_SYSTEM\legal')
    Ensure-Directory -Path (Join-Path $vo3Root '01_SYSTEM\monetization')

    $docs = @('BASE_SYSTEM.md', 'ROADMAP.md', 'WORKFLOWS.md', 'KPI.md', 'tasks_backlog.md')
    foreach ($doc in $docs) {
        $path = Join-Path $baseDir $doc
        $content = Get-DocContent -Name $doc -Vo3lkrRoot $vo3Root
        Write-TextFileWithBackup -Path $path -Content $content -Overwrite:$Overwrite
    }

    Write-Host "\nBootstrap complete." -ForegroundColor Cyan
    Write-Host "Base docs: $baseDir" -ForegroundColor Cyan
}

switch ($Command) {
    'audit' { Invoke-Audit }
    'bootstrap' { Invoke-Bootstrap -Overwrite:$Overwrite }
    'help' {
        Write-Host "vo3lkr.ps1" -ForegroundColor Cyan
        Write-Host "Usage:" -ForegroundColor Cyan
        Write-Host "  pwsh ./vo3lkr.ps1 audit" -ForegroundColor Cyan
        Write-Host "  pwsh ./vo3lkr.ps1 bootstrap [-Overwrite]" -ForegroundColor Cyan
    }
}
