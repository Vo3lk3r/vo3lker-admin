[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [ValidateSet('audit', 'bootstrap', 'verify', 'autopilot', 'paths', 'help')]
  [string]$Command = 'help',

  [switch]$Overwrite,

  # verify flags
  [switch]$SkipVenv,
  [switch]$SkipDeps,
  [switch]$SkipCompile,
  [switch]$SkipTests,
  [switch]$Smoke,
  [switch]$SkipAudit,
  [switch]$SkipStatepack,
  [switch]$Daily,

  # autopilot flags
  [switch]$Verify,
  [switch]$SkipVerify,
  [switch]$Statepack,
  # mirror verify semantics for autopilot (conflicts with -Statepack)
  [switch]$SkipDaily,
  [switch]$Ingest,
  [string[]]$Connectors,
  [switch]$Content,
  [int]$ContentLimit,
  [switch]$ContentNext,
  [Nullable[bool]]$CasePack,
  [string]$CaseId,
  [switch]$ComplianceSnapshot,
  [string]$SnapshotMode,
  [string]$DateFrom,
  [string]$DateTo,
  [string]$SnapshotOut,
  [switch]$BuildStatepack,
  [switch]$BuildSupportpack,
  [switch]$DryRun,
  [string]$Date,
  [string]$Config,
  [string]$SsoTRoot,
  [switch]$Reprocess,
  [int]$Limit,
  [string]$Only,
  [switch]$NoDigest,
  [switch]$Json,

  [Alias('Input')]
  [string]$InputPath = 'data/input.txt',
  [string]$Out = 'output',
  [string]$StatepackOut = 'exports',
  [string]$StatepackPrefix = 'VO3LK3R_STATEPACK',
  [switch]$CI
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

function Assert-PatchesSizeGuard {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $patchesDir = Join-Path $RepoRoot 'patches'
  if (-not (Test-Path -LiteralPath $patchesDir)) {
    return
  }

  $maxMb = 25
  $raw = ($env:VO3LK3R_PATCH_MAX_MB ?? '').Trim()
  if ($raw) {
    $parsed = 0
    if (-not [int]::TryParse($raw, [ref]$parsed)) {
      throw "VO3LK3R_PATCH_MAX_MB must be an integer. Given: '$raw'"
    }
    if ($parsed -lt 1) {
      throw "VO3LK3R_PATCH_MAX_MB must be >= 1. Given: '$raw'"
    }
    $maxMb = $parsed
  }

  [int64]$maxBytes = [int64]$maxMb * 1MB

  $bad = @(
    Get-ChildItem -LiteralPath $patchesDir -Recurse -File -Force -ErrorAction SilentlyContinue |
    Where-Object { $_.Length -gt $maxBytes } |
    Sort-Object @(
      @{ Expression = 'Length'; Descending = $true },
      @{ Expression = 'FullName'; Descending = $false }
    )
  )

  if ($bad.Count -gt 0) {
    $bad |
    Select-Object FullName, @{ n = 'MB'; e = { [math]::Round($_.Length / 1MB, 1) } } |
    Format-Table -AutoSize |
    Out-String |
    Write-Host

    throw 'Oversized file(s) in patches/ detected; move to archive/exports and rerun.'
  }

  Write-Host "[OK] patches size guard ($maxMb MB)" -ForegroundColor Green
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

function New-SupportPack {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$RunId,
    [Parameter(Mandatory = $true)][string]$FailureStep,
    [Parameter(Mandatory = $true)][string]$ErrorMessage,
    [int]$ExitCode = 1,
    [string]$StatepackPath,
    [string]$AutopilotDir
  )

  $supportRoot = Join-Path $RepoRoot 'output/supportpacks'
  New-DirectoryIfMissing -Path $supportRoot
  $tmpDir = Join-Path $supportRoot ("tmp_" + $RunId)
  if (Test-Path -LiteralPath $tmpDir) { Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue }
  New-Item -ItemType Directory -Path $tmpDir -Force | Out-Null

  $addIf = {
    param($path, $destSub)
    if (-not $path) { return }
    if (-not (Test-Path -LiteralPath $path)) { return }
    $dest = Join-Path $tmpDir $destSub
    New-DirectoryIfMissing -Path (Split-Path -Parent $dest)
    if (Test-Path -LiteralPath $path -PathType Container) {
      Copy-Item -LiteralPath $path -Destination $dest -Recurse -Force
    }
    else {
      Copy-Item -LiteralPath $path -Destination $dest -Force
    }
  }

  # Collect artifacts
  & $addIf (Join-Path $RepoRoot 'output\AUTOPILOT_SUMMARY.json') 'autopilot\AUTOPILOT_SUMMARY.json'
  & $addIf (Join-Path $RepoRoot 'output\AUTOPILOT_SUMMARY.md') 'autopilot\AUTOPILOT_SUMMARY.md'
  if ($AutopilotDir -and (Test-Path -LiteralPath $AutopilotDir)) {
    & $addIf $AutopilotDir 'autopilot\run'
  }
  & $addIf (Join-Path $RepoRoot 'output\statepack_last.json') 'statepack\statepack_last.json'
  if ($StatepackPath) {
    & $addIf $StatepackPath ('statepack\' + (Split-Path -Leaf $StatepackPath))
  }
  & $addIf (Join-Path $RepoRoot '01_SYSTEM\config\autopilot.json') 'config\autopilot.json'
  & $addIf (Join-Path $RepoRoot '01_SYSTEM\registers') 'registers'

  # Report
  $branch = ''
  try { $branch = (& git -C $RepoRoot rev-parse --abbrev-ref HEAD 2>$null).Trim() } catch { $branch = '' }
  $headSha = ''
  try { $headSha = (& git -C $RepoRoot rev-parse --short HEAD 2>$null).Trim() } catch { $headSha = '' }
  $ts = (Get-Date).ToString('o')
  $report = @"
# Support Pack
- RunId: $RunId
- Timestamp: $ts
- RepoRoot: $RepoRoot
- Branch: $branch
- HEAD: $headSha
- FailureStep: $FailureStep
- ExitCode: $ExitCode
- Error: $ErrorMessage
- StatepackPath: $StatepackPath

## Quick Commands
- git status
- git log -1
- pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack -SkipDaily

## Checklist
- Prüfe AUTOPILOT_SUMMARY.json/.md im Pack.
- Prüfe statepack_last.json und das ZIP.
- Prüfe registers/config auf fehlende Felder.
- Repliziere den Run mit obigem Befehl.
"@
  $reportPath = Join-Path $tmpDir 'supportpack_report.md'
  Set-Content -LiteralPath $reportPath -Value $report -Encoding UTF8

  $zipPath = Join-Path $supportRoot ("SUPPORTPACK_{0}.zip" -f $RunId)
  if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }
  Compress-Archive -Path (Join-Path $tmpDir '*') -DestinationPath $zipPath -Force -CompressionLevel Optimal
  if (-not (Test-Path -LiteralPath $zipPath)) { throw "Supportpack zip not created: $zipPath" }
  Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
  Write-Host "[OK] Supportpack: $zipPath" -ForegroundColor Cyan
  return $zipPath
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

  Assert-PatchesSizeGuard -RepoRoot $RepoRoot

  function Sync-SsotBaselineIfMissing {
    param(
      [Parameter(Mandatory = $true)][string]$RepoRoot,
      [Parameter(Mandatory = $true)][string]$SsotRoot
    )

    $repoSsotRoot = Join-Path $RepoRoot '01_SYSTEM'
    $repoRegisters = Join-Path $repoSsotRoot 'registers'
    $repoSchemas = Join-Path $repoSsotRoot 'schemas'

    $targetRegisters = Join-Path $SsotRoot 'registers'
    $targetSchemas = Join-Path $SsotRoot 'schemas'
    New-DirectoryIfMissing -Path $targetRegisters
    New-DirectoryIfMissing -Path $targetSchemas

    foreach ($reg in $FolderSpec.Registers) {
      $srcCsv = Join-Path $repoRegisters ("{0}.csv" -f $reg.Name)
      $srcSchema = Join-Path $repoSchemas ("{0}.schema.json" -f $reg.Name)
      $dstCsv = Join-Path $targetRegisters ("{0}.csv" -f $reg.Name)
      $dstSchema = Join-Path $targetSchemas ("{0}.schema.json" -f $reg.Name)

      if ((Test-Path -LiteralPath $srcCsv) -and (-not (Test-Path -LiteralPath $dstCsv))) {
        Copy-Item -LiteralPath $srcCsv -Destination $dstCsv -Force
      }
      if ((Test-Path -LiteralPath $srcSchema) -and (-not (Test-Path -LiteralPath $dstSchema))) {
        Copy-Item -LiteralPath $srcSchema -Destination $dstSchema -Force
      }
    }
  }

  # If a global SSOT exists, keep it in sync with the repo baseline for required registers/schemas.
  # This keeps the verify/audit gate green when new mandatory registers are added.
  $candidateGlobalSsot = Join-Path $Vo3lkrRoot '01_SYSTEM'
  if (Test-Path -LiteralPath $candidateGlobalSsot) {
    Sync-SsotBaselineIfMissing -RepoRoot $RepoRoot -SsotRoot $candidateGlobalSsot
  }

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

  function Assert-SsotRegistersStrict {
    param(
      [Parameter(Mandatory = $true)][string]$SsotRoot,
      [Parameter(Mandatory = $true)][string]$Label
    )

    $registersDir = Join-Path $SsotRoot 'registers'
    $schemasDir = Join-Path $SsotRoot 'schemas'

    $errors = New-Object System.Collections.Generic.List[string]

    if (-not (Test-Path -LiteralPath $registersDir)) {
      $errors.Add("Missing registers directory ($Label): $registersDir (run: $($FolderSpec.BootstrapHint))")
    }
    if (-not (Test-Path -LiteralPath $schemasDir)) {
      $errors.Add("Missing schemas directory ($Label): $schemasDir (run: $($FolderSpec.BootstrapHint))")
    }

    foreach ($reg in $FolderSpec.Registers) {
      $csvPath = Join-Path $registersDir ("{0}.csv" -f $reg.Name)
      $schemaPath = Join-Path $schemasDir ("{0}.schema.json" -f $reg.Name)

      if (-not (Test-Path -LiteralPath $csvPath)) {
        $errors.Add("Missing register CSV ($Label): $csvPath (run: $($FolderSpec.BootstrapHint))")
        continue
      }
      if (-not (Test-Path -LiteralPath $schemaPath)) {
        $errors.Add("Missing schema JSON ($Label): $schemaPath (run: $($FolderSpec.BootstrapHint))")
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
        $errors.Add("Invalid CSV header (empty) ($Label): $csvPath")
        continue
      }

      $headerCols = @($header -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
      if (-not $headerCols -or $headerCols.Count -eq 0) {
        $errors.Add("Invalid CSV header (no columns) ($Label): $csvPath")
        continue
      }

      $schema = $null
      try {
        $schema = (Get-Content -LiteralPath $schemaPath -Raw -ErrorAction Stop | ConvertFrom-Json)
      }
      catch {
        $errors.Add("Invalid schema JSON (cannot parse) ($Label): $schemaPath")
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
        $errors.Add("Schema has no required fields ($Label): $schemaPath")
        continue
      }

      if ($headerCols.Count -ne $required.Count) {
        $errors.Add("Header/schema length mismatch ($Label) for '$($reg.Name)': $csvPath (header=$($headerCols.Count)) vs $schemaPath (required=$($required.Count))")
        continue
      }

      $orderMismatch = $false
      for ($i = 0; $i -lt $required.Count; $i++) {
        if ($headerCols[$i] -ne $required[$i]) {
          $orderMismatch = $true
          break
        }
      }

      if ($orderMismatch) {
        $errors.Add("Header/schema order mismatch ($Label) for '$($reg.Name)': header must equal schema.required in exact order")
        continue
      }

      Write-Host "[OK] $Label/$($reg.Name) -> header matches schema.required (strict order)" -ForegroundColor Green
    }

    if ($errors.Count -gt 0) {
      foreach ($e in $errors) {
        Write-Host "[FAIL] $e" -ForegroundColor Red
      }
      throw "SSOT / Registers validation failed ($Label). Run: $($FolderSpec.BootstrapHint)"
    }
  }

  Write-Host "`n--- SSOT / Registers (repo baseline) ---" -ForegroundColor Cyan
  $ssotRootRepo = Join-Path $RepoRoot '01_SYSTEM'
  Assert-SsotRegistersStrict -SsotRoot $ssotRootRepo -Label 'repo'

  # Validate the resolved SSOT root: prefer global <Vo3lk3r>\01_SYSTEM when present; otherwise fall back to repo baseline.
  $ssotRootResolved = Join-Path $Vo3lkrRoot '01_SYSTEM'
  if (-not (Test-Path -LiteralPath $ssotRootResolved)) {
    $ssotRootResolved = $ssotRootRepo
  }
  Write-Host "`n--- SSOT / Registers (resolved ssot-root) ---" -ForegroundColor Cyan
  Assert-SsotRegistersStrict -SsotRoot $ssotRootResolved -Label 'ssot-root'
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
  # Contract: repo-tracked SSOT is authoritative; bootstrap copies those baseline files into the global SSOT root.
  # Do not write to tracked repo registries during normal runs.
  $registersDirGlobal = Join-Path $Vo3lkrRoot '01_SYSTEM\registers'
  $schemasDirGlobal = Join-Path $Vo3lkrRoot '01_SYSTEM\schemas'
  New-DirectoryIfMissing -Path $registersDirGlobal
  New-DirectoryIfMissing -Path $schemasDirGlobal

  $registersDirRepo = Join-Path $RepoRoot '01_SYSTEM\registers'
  $schemasDirRepo = Join-Path $RepoRoot '01_SYSTEM\schemas'

  foreach ($reg in $FolderSpec.Registers) {
    $csvPathRepo = Join-Path $registersDirRepo ("{0}.csv" -f $reg.Name)
    $schemaPathRepo = Join-Path $schemasDirRepo ("{0}.schema.json" -f $reg.Name)
    if (-not (Test-Path -LiteralPath $csvPathRepo)) {
      throw "Repo SSOT register missing: $csvPathRepo"
    }
    if (-not (Test-Path -LiteralPath $schemaPathRepo)) {
      throw "Repo SSOT schema missing: $schemaPathRepo"
    }

    $csvContent = (Get-Content -LiteralPath $csvPathRepo -Raw -ErrorAction Stop)
    if (-not ($csvContent.Trim())) {
      throw "Repo SSOT register is empty: $csvPathRepo"
    }

    $schemaContent = (Get-Content -LiteralPath $schemaPathRepo -Raw -ErrorAction Stop)
    if (-not ($schemaContent.Trim())) {
      throw "Repo SSOT schema is empty: $schemaPathRepo"
    }

    $csvPathGlobal = Join-Path $registersDirGlobal ("{0}.csv" -f $reg.Name)
    $schemaPathGlobal = Join-Path $schemasDirGlobal ("{0}.schema.json" -f $reg.Name)

    Write-TextFileWithBackup -Path $csvPathGlobal -Content $csvContent -Overwrite:$Overwrite
    Write-TextFileWithBackup -Path $schemaPathGlobal -Content $schemaContent -Overwrite:$Overwrite
  }

  Write-Host "\nBootstrap complete." -ForegroundColor Cyan
  Write-Host "Base docs: $baseDir" -ForegroundColor Cyan
}

function Get-VenvPythonPath {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $venvDir = Join-Path $RepoRoot '.venv'
  if ($IsWindows) {
    return (Join-Path $venvDir 'Scripts\python.exe')
  }
  return (Join-Path $venvDir 'bin/python')
}

function New-RepoVenvIfMissing {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $venvDir = Join-Path $RepoRoot '.venv'
  if (Test-Path -LiteralPath $venvDir) {
    return @{ Created = $false; Command = '(exists)'; ExitCode = 0 }
  }

  Write-Host "[VERIFY] .venv missing; creating venv..." -ForegroundColor Cyan

  $attempts = @()
  if ($IsWindows) {
    $attempts += , @('py', @('-3.12', '-m', 'venv', $venvDir))
    $attempts += , @('py', @('-3', '-m', 'venv', $venvDir))
    $attempts += , @('python', @('-m', 'venv', $venvDir))
  }
  else {
    $attempts += , @('python3', @('-m', 'venv', $venvDir))
    $attempts += , @('python', @('-m', 'venv', $venvDir))
  }

  foreach ($a in $attempts) {
    $exe = $a[0]
    $args = $a[1]
    $cmdDisplay = "$exe $($args -join ' ')"

    try {
      & $exe @args
      if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $venvDir)) {
        return @{ Created = $true; Command = $cmdDisplay; ExitCode = 0 }
      }
    }
    catch {
      # try next
    }
  }

  throw "Failed to create .venv at '$venvDir'. Tried: $($attempts | ForEach-Object { $_[0] + ' ' + (($_[1]) -join ' ') } -join ' | ')"
}

function Invoke-Verify {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot,
    [Parameter(Mandatory = $true)][string]$InputPath,
    [Parameter(Mandatory = $true)][string]$Out,
    [Parameter(Mandatory = $true)][string]$StatepackOut,
    [Parameter(Mandatory = $true)][string]$StatepackPrefix,
    [switch]$SkipVenv,
    [switch]$SkipDeps,
    [switch]$SkipCompile,
    [switch]$SkipTests,
    [switch]$Smoke,
    [switch]$SkipAudit,
    [switch]$SkipStatepack,
    [switch]$CI
  )

  $steps = @(
    @{ Name = 'Ensure .venv'; Skip = [bool]$SkipVenv },
    @{ Name = 'Install deps (requirements.txt)'; Skip = [bool]$SkipDeps },
    @{ Name = 'Compile src (compileall)'; Skip = [bool]$SkipCompile },
    @{ Name = 'Run tests (tests/run.py --mode all)'; Skip = [bool]$SkipTests },
    @{ Name = 'Patches size guard (patches/ <= limit)'; Skip = $false },
    @{ Name = 'Governance audit (vo3lkr.ps1 audit)'; Skip = [bool]$SkipAudit },
    @{ Name = 'Build statepack (git archive)'; Skip = [bool]$SkipStatepack }
  )

  $startedAt = Get-Date
  $results = New-Object System.Collections.Generic.List[object]
  $failure = $null

  $inputAbs = if ([System.IO.Path]::IsPathRooted($InputPath)) {
    [System.IO.Path]::GetFullPath($InputPath)
  }
  else {
    [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $InputPath))
  }

  $outDirAbs = if ([System.IO.Path]::IsPathRooted($Out)) {
    [System.IO.Path]::GetFullPath($Out)
  }
  else {
    [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $Out))
  }

  $statepackOutRel = $StatepackOut
  $statepackOutAbs = $null
  if ([System.IO.Path]::IsPathRooted($StatepackOut)) {
    $candidate = [System.IO.Path]::GetFullPath($StatepackOut)
    $repoRootFull = [System.IO.Path]::GetFullPath($RepoRoot)
    if ($candidate.StartsWith($repoRootFull, [System.StringComparison]::OrdinalIgnoreCase)) {
      $statepackOutRel = $candidate.Substring($repoRootFull.Length).TrimStart('\', '/')
      $statepackOutAbs = $candidate
    }
    else {
      throw "StatepackOut must be a path inside the repo root (relative preferred). Given: $StatepackOut"
    }
  }
  else {
    $statepackOutAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $StatepackOut))
  }

  New-DirectoryIfMissing -Path $outDirAbs
  $summaryPath = Join-Path $outDirAbs 'VERIFY_SUMMARY.json'

  $venvPythonResolved = [System.IO.Path]::GetFullPath((Get-VenvPythonPath -RepoRoot $RepoRoot))

  function Add-StepResult {
    param(
      [Parameter(Mandatory = $true)][string]$Name,
      [Parameter(Mandatory = $true)][string]$Status,
      [Parameter(Mandatory = $true)][double]$Seconds,
      [string]$Command,
      [int]$ExitCode = 0,
      [string]$Message
    )
    $results.Add([pscustomobject]@{
        name      = $Name
        status    = $Status
        seconds   = [Math]::Round($Seconds, 3)
        command   = $Command
        exit_code = $ExitCode
        message   = $Message
      }) | Out-Null
  }

  function Run-Step {
    param(
      [Parameter(Mandatory = $true)][int]$Index,
      [Parameter(Mandatory = $true)][int]$Total,
      [Parameter(Mandatory = $true)][string]$Name,
      [Parameter(Mandatory = $true)][bool]$Skip,
      [Parameter(Mandatory = $true)][string]$CommandDisplay,
      [Parameter(Mandatory = $true)][scriptblock]$Action
    )

    $label = "Step $Index/$Total"
    if ($Skip) {
      Write-Host "[VERIFY] ${label}: $Name (SKIP)" -ForegroundColor Yellow
      Add-StepResult -Name $Name -Status 'skipped' -Seconds 0 -Command $CommandDisplay -ExitCode 0
      return
    }

    Write-Host "[VERIFY] ${label}: $Name" -ForegroundColor Cyan
    $sw = [System.Diagnostics.Stopwatch]::StartNew()

    try {
      $global:LASTEXITCODE = 0
      & $Action
      $sw.Stop()

      $exitCode = if ($LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
      if ($exitCode -ne 0) {
        throw "Non-zero exit code: $exitCode"
      }

      Write-Host ("[OK] {0} ({1:N2}s)" -f $Name, $sw.Elapsed.TotalSeconds) -ForegroundColor Green
      Add-StepResult -Name $Name -Status 'ok' -Seconds $sw.Elapsed.TotalSeconds -Command $CommandDisplay -ExitCode 0
    }
    catch {
      $sw.Stop()
      $exitCode = if ($LASTEXITCODE) { [int]$LASTEXITCODE } else { 1 }
      $msg = $_.Exception.Message

      Write-Host "[FAIL] $Name" -ForegroundColor Red
      Write-Host "       Command: $CommandDisplay" -ForegroundColor Red
      Write-Host "       ExitCode: $exitCode" -ForegroundColor Red
      Write-Host "       Error: $msg" -ForegroundColor Red

      Add-StepResult -Name $Name -Status 'fail' -Seconds $sw.Elapsed.TotalSeconds -Command $CommandDisplay -ExitCode $exitCode -Message $msg
      throw
    }
  }

  $total = $steps.Count

  try {
    # Step 1: venv
    $step1Cmd = "(create venv if missing at $([System.IO.Path]::GetFullPath((Join-Path $RepoRoot '.venv'))))"
    Run-Step -Index 1 -Total $total -Name $steps[0].Name -Skip $steps[0].Skip -CommandDisplay $step1Cmd -Action {
      $null = New-RepoVenvIfMissing -RepoRoot $RepoRoot
    }

    if (-not (Test-Path -LiteralPath $venvPythonResolved)) {
      throw "Venv python not found at '$venvPythonResolved'. Cannot continue verify pipeline."
    }

    # Step 2: deps
    $reqPath = Join-Path $RepoRoot 'requirements.txt'
    $step2Cmd = "`"$venvPythonResolved`" -m pip install -r `"$reqPath`""
    Run-Step -Index 2 -Total $total -Name $steps[1].Name -Skip $steps[1].Skip -CommandDisplay $step2Cmd -Action {
      if (-not (Test-Path -LiteralPath $reqPath)) {
        throw "requirements.txt not found: $reqPath"
      }
      & $venvPythonResolved -m pip install -r $reqPath
    }

    # Step 3: compile
    $srcDir = Join-Path $RepoRoot 'src'
    $step3Cmd = "`"$venvPythonResolved`" -m compileall `"$srcDir`""
    Run-Step -Index 3 -Total $total -Name $steps[2].Name -Skip $steps[2].Skip -CommandDisplay $step3Cmd -Action {
      & $venvPythonResolved -m compileall $srcDir
    }

    # Step 4: tests
    $testsRunner = Join-Path $RepoRoot 'tests\run.py'
    $step4Cmd = "`"$venvPythonResolved`" -u `"$testsRunner`" --mode all --input `"$inputAbs`" --out `"$outDirAbs`""
    Run-Step -Index 4 -Total $total -Name $steps[3].Name -Skip $steps[3].Skip -CommandDisplay $step4Cmd -Action {
      & $venvPythonResolved -u $testsRunner --mode all --input $inputAbs --out $outDirAbs

      if ($Smoke) {
        $smokeScript = Join-Path $RepoRoot 'tools\smoke_tagging.ps1'
        if (-not (Test-Path -LiteralPath $smokeScript)) {
          throw "Smoke script not found: $smokeScript"
        }
        & pwsh -NoProfile -ExecutionPolicy Bypass -File $smokeScript
      }
    }

    # Step 5: patches size guard
    $step5Cmd = 'patches size guard (VO3LK3R_PATCH_MAX_MB or default 25MB)'
    Run-Step -Index 5 -Total $total -Name $steps[4].Name -Skip $steps[4].Skip -CommandDisplay $step5Cmd -Action {
      Assert-PatchesSizeGuard -RepoRoot $RepoRoot
    }

    # Step 6: audit
    $step6Cmd = 'pwsh ./vo3lkr.ps1 audit'
    Run-Step -Index 6 -Total $total -Name $steps[5].Name -Skip $steps[5].Skip -CommandDisplay $step6Cmd -Action {
      Invoke-Audit -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot
    }

    # Step 7: statepack
    $makeZipScript = Join-Path $RepoRoot 'tools\make_repo_root_zip.ps1'
    $step7Cmd = "pwsh ./tools/make_repo_root_zip.ps1 -OutDir $statepackOutRel -Prefix $StatepackPrefix"
    Run-Step -Index 7 -Total $total -Name $steps[6].Name -Skip $steps[6].Skip -CommandDisplay $step7Cmd -Action {
      if (-not (Test-Path -LiteralPath $makeZipScript)) {
        throw "Statepack script not found: $makeZipScript"
      }
      New-DirectoryIfMissing -Path $statepackOutAbs
      & pwsh -NoProfile -ExecutionPolicy Bypass -File $makeZipScript -OutDir $statepackOutRel -Prefix $StatepackPrefix
    }
  }
  catch {
    $failure = $_
  }
  finally {
    $pythonExe = $venvPythonResolved
    try {
      if (Test-Path -LiteralPath $venvPythonResolved) {
        $pythonExe = (& $venvPythonResolved -c "import sys; print(sys.executable)") -join "`n"
        $pythonExe = $pythonExe.Trim()
      }
    }
    catch {
      $pythonExe = $venvPythonResolved
    }

    $finishedAt = Get-Date
    $overall = if ($failure) { 'fail' } else { 'ok' }

    $failureMessage = $null
    if ($failure) {
      try { $failureMessage = $failure.Exception.Message } catch { $failureMessage = "$failure" }
    }

    $stepsOut = @()
    try { $stepsOut = $results.ToArray() } catch { $stepsOut = @($results) }

    $summary = [pscustomobject]@{
      verify_version = 1
      status         = $overall
      started_at     = $startedAt.ToString('o')
      finished_at    = $finishedAt.ToString('o')
      total_seconds  = [Math]::Round(($finishedAt - $startedAt).TotalSeconds, 3)
      repo_root      = $RepoRoot
      vo3lkr_root    = $Vo3lkrRoot
      venv_python    = $venvPythonResolved
      sys_executable = $pythonExe
      input          = $inputAbs
      out_dir        = $outDirAbs
      statepack_out  = $statepackOutAbs
      statepack_pref = $StatepackPrefix
      ci             = [bool]$CI
      steps          = $stepsOut
      failure        = $failureMessage
    }

    $summaryJson = $summary | ConvertTo-Json -Depth 20
    Set-Content -LiteralPath $summaryPath -Value $summaryJson -Encoding utf8

    Write-Host "`n[VERIFY] Summary written: $summaryPath" -ForegroundColor Cyan
    if (-not $failure) {
      Write-Host "[VERIFY] DONE" -ForegroundColor Green
    }
  }

  if ($failure) {
    throw $failure
  }
}

function Resolve-AutopilotHome {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$DetectedVo3lkrRoot
  )

  $envHome = ($env:VO3LK3R_HOME ?? '').Trim()
  if ($envHome) {
    try {
      $candidate = (Resolve-Path -LiteralPath $envHome).Path
      if (Test-Path -LiteralPath $candidate) {
        return $candidate
      }
    }
    catch {
      # ignore
    }
  }

  if ($DetectedVo3lkrRoot) {
    return $DetectedVo3lkrRoot
  }

  if ($IsWindows) {
    $userProfile = ($env:USERPROFILE ?? '').Trim()
    if ($userProfile) {
      $candidate = Join-Path $userProfile 'Vo3lk3r'
      if (Test-Path -LiteralPath $candidate) {
        return (Resolve-Path -LiteralPath $candidate).Path
      }
    }
  }

  return $null
}

function Resolve-AutopilotDate {
  param(
    [string]$Date
  )

  if (-not $Date) {
    return (Get-Date).ToString('yyyy-MM-dd')
  }

  try {
    $null = [DateTime]::ParseExact($Date, 'yyyy-MM-dd', [System.Globalization.CultureInfo]::InvariantCulture)
    return $Date
  }
  catch {
    throw "Invalid -Date '$Date' (expected YYYY-MM-DD)"
  }
}

function Resolve-AutopilotPaths {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$AutopilotHome,
    [string]$Config,
    [string]$SsoTRoot,
    [string]$Out,
    [string]$StatepackOut
  )

  $repoRootFull = [System.IO.Path]::GetFullPath($RepoRoot)

  $outRel = $Out
  $outAbs = if ([System.IO.Path]::IsPathRooted($Out)) {
    [System.IO.Path]::GetFullPath($Out)
  }
  else {
    [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $Out))
  }

  $ssotAbs = $null
  if ($SsoTRoot) {
    $ssotAbs = if ([System.IO.Path]::IsPathRooted($SsoTRoot)) {
      [System.IO.Path]::GetFullPath($SsoTRoot)
    }
    else {
      [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $SsoTRoot))
    }
  }
  elseif ($AutopilotHome) {
    $ssotAbs = [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome '01_SYSTEM'))
  }
  else {
    # repo-safe fallback (ignored by git)
    $ssotAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\ssot_autopilot'))
  }

  $configAbs = $null
  if ($Config) {
    $configAbs = if ([System.IO.Path]::IsPathRooted($Config)) {
      [System.IO.Path]::GetFullPath($Config)
    }
    else {
      if ($AutopilotHome) {
        [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome $Config))
      }
      else {
        [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $Config))
      }
    }
  }
  elseif ($AutopilotHome) {
    $configAbs = [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome '01_SYSTEM\base\CONNECTOR_CONFIG.json'))
  }
  else {
    $configAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot '01_SYSTEM\base\CONNECTOR_CONFIG.json'))
  }

  $templateAbs = $null
  if ($AutopilotHome) {
    $templateAbs = [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome '01_SYSTEM\base\CONNECTOR_CONFIG.template.json'))
  }
  else {
    $templateAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot '01_SYSTEM\base\CONNECTOR_CONFIG.template.json'))
  }

  # StatepackOut must stay inside repo root; reuse verify rules.
  $statepackOutRel = $StatepackOut
  $statepackOutAbs = $null
  if ([System.IO.Path]::IsPathRooted($StatepackOut)) {
    $candidate = [System.IO.Path]::GetFullPath($StatepackOut)
    if ($candidate.StartsWith($repoRootFull, [System.StringComparison]::OrdinalIgnoreCase)) {
      $statepackOutRel = $candidate.Substring($repoRootFull.Length).TrimStart('\\', '/')
      $statepackOutAbs = $candidate
    }
    else {
      throw "StatepackOut must be a path inside the repo root (relative preferred). Given: $StatepackOut"
    }
  }
  else {
    $statepackOutAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $StatepackOut))
  }

  return [pscustomobject]@{
    out_rel           = $outRel
    out_abs           = $outAbs
    ssot_root_abs     = $ssotAbs
    config_abs        = $configAbs
    template_abs      = $templateAbs
    statepack_out_rel = $statepackOutRel
    statepack_out_abs = $statepackOutAbs
  }
}

function Ensure-AutopilotConfig {
  param(
    [Parameter(Mandatory = $true)][string]$ConfigPath,
    [Parameter(Mandatory = $true)][string]$TemplatePath
  )

  if (Test-Path -LiteralPath $ConfigPath) {
    return @{ ensured = $true; action = 'exists'; path = $ConfigPath }
  }

  if (Test-Path -LiteralPath $TemplatePath) {
    try {
      $destDir = Split-Path -Parent $ConfigPath
      New-DirectoryIfMissing -Path $destDir
      Copy-Item -LiteralPath $TemplatePath -Destination $ConfigPath
      Write-Host "[WRITE] $ConfigPath (copied from template)" -ForegroundColor Green
      return @{ ensured = $true; action = 'copied_template'; path = $ConfigPath; template = $TemplatePath }
    }
    catch {
      $msg = ($_.Exception.Message ?? "copy failed")
      throw "Failed to create CONNECTOR_CONFIG.json from template. Template: $TemplatePath. Target: $ConfigPath. Error: $msg"
    }
  }

  # No template file available. Create a minimal config so Python can apply builtin defaults.
  try {
    $destDir = Split-Path -Parent $ConfigPath
    New-DirectoryIfMissing -Path $destDir
    Set-Content -LiteralPath $ConfigPath -Value "{}" -Encoding utf8
    Write-Host "[WRITE] $ConfigPath (created minimal config; template missing)" -ForegroundColor Yellow
    Write-Host "[INFO] To customize connectors, add template: $TemplatePath" -ForegroundColor Yellow
    return @{ ensured = $true; action = 'created_minimal'; path = $ConfigPath; template = $TemplatePath }
  }
  catch {
    $msg = ($_.Exception.Message ?? 'write failed')
    throw "Missing CONNECTOR_CONFIG.json and template, and failed to create minimal config. Please run bootstrap or restore template. Expected config: $ConfigPath. Expected template: $TemplatePath. Error: $msg"
  }
}

function Invoke-AutopilotStatepack {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$StatepackOutRel,
    [Parameter(Mandatory = $true)][string]$StatepackOutAbs,
    [Parameter(Mandatory = $true)][string]$StatepackPrefix
  )

  $exportsDir = (Resolve-Path -LiteralPath $StatepackOutAbs).Path
  $before = @{}
  Get-ChildItem -LiteralPath $exportsDir -Filter "${StatepackPrefix}_*.zip" -ErrorAction SilentlyContinue | ForEach-Object {
    $before[$_.FullName] = $true
  }

  $makeZipScript = Join-Path $RepoRoot 'tools\make_repo_root_zip.ps1'
  if (-not (Test-Path -LiteralPath $makeZipScript)) {
    throw "Statepack script not found: $makeZipScript"
  }

  New-DirectoryIfMissing -Path $StatepackOutAbs
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $makeZipScript -OutDir $StatepackOutRel -Prefix $StatepackPrefix | Out-Host
  if ($LASTEXITCODE -ne 0) {
    throw "Statepack build failed with exit code: $LASTEXITCODE"
  }

  $after = @()
  Get-ChildItem -LiteralPath $exportsDir -Filter "${StatepackPrefix}_*.zip" -ErrorAction SilentlyContinue | ForEach-Object {
    if (-not $before.ContainsKey($_.FullName)) {
      $after += $_.FullName
    }
  }

  if (-not $after -or $after.Count -le 0) {
    # Fallback: choose latest matching zip.
    $latest = Get-ChildItem -LiteralPath $exportsDir -Filter "${StatepackPrefix}_*.zip" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime | Select-Object -Last 1
    if (-not $latest) {
      throw "Statepack ZIP not found in: $exportsDir"
    }
    return $latest.FullName
  }

  return ($after | Sort-Object | Select-Object -First 1)
}

function Write-AutopilotSummary {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][psobject]$Summary,
    [Parameter(Mandatory = $true)][string]$FileStamp
  )

  $outDir = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output'))
  New-DirectoryIfMissing -Path $outDir

  $jsonPath = Join-Path $outDir 'AUTOPILOT_SUMMARY.json'
  $mdPath = Join-Path $outDir 'AUTOPILOT_SUMMARY.md'

  $jsonTsPath = Join-Path $outDir "AUTOPILOT_SUMMARY_${FileStamp}.json"
  $mdTsPath = Join-Path $outDir "AUTOPILOT_SUMMARY_${FileStamp}.md"

  $json = $Summary | ConvertTo-Json -Depth 30
  Set-Content -LiteralPath $jsonPath -Value $json -Encoding utf8
  Set-Content -LiteralPath $jsonTsPath -Value $json -Encoding utf8

  $lines = @(
    '# AUTOPILOT SUMMARY',
    '',
    "- timestamp: $($Summary.timestamp)",
    "- date: $($Summary.date)",
    "- verify: $($Summary.verify_ran) (ok=$($Summary.verify_ok))",
    "- daily: ok=$($Summary.daily_ok)",
    "- statepack: $($Summary.statepack_ran) (ok=$($Summary.statepack_ok))",
    '',
    '## Paths',
    "- out: $($Summary.paths.out)",
    "- ssot_root: $($Summary.paths.ssot_root)",
    "- config: $($Summary.paths.config)",
    "- digest: $($Summary.paths.digest)",
    "- statepack: $($Summary.paths.statepack)",
    '',
    '## Exit Codes',
    "- verify: $($Summary.exit_codes.verify)",
    "- daily: $($Summary.exit_codes.daily)",
    "- statepack: $($Summary.exit_codes.statepack)"
  )

  Set-Content -LiteralPath $mdPath -Value ($lines -join "`n") -Encoding utf8
  Set-Content -LiteralPath $mdTsPath -Value ($lines -join "`n") -Encoding utf8
  Write-Host "[OK] Autopilot summary written: $jsonPath" -ForegroundColor Green
  Write-Host "[OK] Autopilot summary written: $mdPath" -ForegroundColor Green

  return [pscustomobject]@{
    json    = $jsonPath
    md      = $mdPath
    json_ts = $jsonTsPath
    md_ts   = $mdTsPath
  }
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
  'verify' {
    $verifyParams = @{
      RepoRoot        = $RepoRoot
      Vo3lkrRoot      = $Vo3lkrRoot
      InputPath       = $InputPath
      Out             = $Out
      StatepackOut    = $StatepackOut
      StatepackPrefix = $StatepackPrefix
    }

    if ($SkipVenv) { $verifyParams.SkipVenv = $true }
    if ($SkipDeps) { $verifyParams.SkipDeps = $true }
    if ($SkipCompile) { $verifyParams.SkipCompile = $true }
    if ($SkipTests) { $verifyParams.SkipTests = $true }
    if ($Smoke) { $verifyParams.Smoke = $true }
    if ($SkipAudit) { $verifyParams.SkipAudit = $true }
    if ($SkipStatepack) { $verifyParams.SkipStatepack = $true }
    if ($CI) { $verifyParams.CI = $true }

    Invoke-Verify @verifyParams
  }
  'autopilot' {
    try {
      # --- PHASE 7: Robust Autopilot Orchestrator ---
      $startedAt = Get-Date
      $stamp = $startedAt.ToString('o')
      $fileStamp = $startedAt.ToString('yyyy-MM-dd_HHmmss')
      $dateStr = Resolve-AutopilotDate -Date $Date
      $dailyDigestPath = ''
      $paths = $null
      $autoHome = $DetectedVo3lkrRoot
      try {
        $paths = Resolve-AutopilotPaths -RepoRoot $RepoRoot -DateStr $dateStr -AutopilotHome $DetectedVo3lkrRoot -StatepackOut $StatepackOut
      }
      catch {
        Write-Warning "Autopilot paths init failed: $($_.Exception.Message)"
        $paths = $null
      }
      $runStamp = $startedAt.ToString('yyyyMMdd_HHmmss')
      $runSha = ''
      try { $runSha = (& git -C $RepoRoot rev-parse --short HEAD 2>$null).Trim() } catch { $runSha = '' }
      $runId = if ($runSha) { "$runStamp`_$runSha" } else { $runStamp }
      $autopilotDir = Join-Path $RepoRoot "output/autopilot/$fileStamp"
      $lockDir = Join-Path $RepoRoot "output/_locks"
      $lockFile = Join-Path $lockDir "autopilot.lock"
      New-Item -ItemType Directory -Force -Path $autopilotDir | Out-Null
      New-Item -ItemType Directory -Force -Path $lockDir | Out-Null
      Write-Host "AUTOPILOT_RUN_ID=$runId" -ForegroundColor Cyan

      # Lock: prevent concurrent runs
      if (Test-Path $lockFile) {
        $lockInfo = Get-Content $lockFile -Raw
        Write-Host "[ERROR] Autopilot lock exists: $lockFile`n$lockInfo" -ForegroundColor Red
        exit 99
      }
      $procId = $PID
      $lockObj = @{ pid = $procId; started_at = $stamp }
      $lockObj | ConvertTo-Json | Set-Content $lockFile -Encoding UTF8
      try {
        function Invoke-Step {
          param([string]$Name, [scriptblock]$Script, [ref]$Steps, [ref]$Outputs, [ref]$Errors, [switch]$DryRun)
          $stepStart = Get-Date
          Write-Host "[AUTOPILOT] Step: $Name ..." -ForegroundColor Cyan
          if ($DryRun) {
            Write-Host "[DRYRUN] Would run: $Name" -ForegroundColor Yellow
            $Steps.Value += @{ name = $Name; status = 'dryrun'; duration_s = 0; notes = 'dry-run' }
            return 0
          }
          try {
            $global:LASTEXITCODE = 0
            $result = & $Script
            if ($global:LASTEXITCODE -ne 0) { throw "ExitCode=$($global:LASTEXITCODE)" }
            $stepEnd = Get-Date
            $Steps.Value += @{ name = $Name; status = 'ok'; duration_s = [Math]::Round(($stepEnd - $stepStart).TotalSeconds, 2); notes = '' }
            if ($result) { $Outputs.Value += $result }
            return 0
          }
          catch {
            $stepEnd = Get-Date
            $err = $_.Exception.Message
            $Steps.Value += @{ name = $Name; status = 'fail'; duration_s = [Math]::Round(($stepEnd - $stepStart).TotalSeconds, 2); notes = $err }
            $Errors.Value += @{ step = $Name; error = $err }
            throw "Step failed: $($Name): $($err)"
          }
        }

        # Load config
        $configPath = Join-Path $RepoRoot '01_SYSTEM/config/autopilot.json'
        $config = @{}
        if (Test-Path $configPath) {
          $config = Get-Content $configPath | ConvertFrom-Json
        }

        # Parse flags and merge with config
        $verifyFlag = if ($SkipVerify.IsPresent) { $false } elseif ($Verify.IsPresent) { $Verify } else { $($config.verify ?? $true) }
        $ingestFlag = if ($SkipDaily.IsPresent) { $false } elseif ($Ingest.IsPresent) { $Ingest } else { $($config.ingest ?? $true) }
        $contentFlag = if ($SkipDaily.IsPresent) { $false } elseif ($Content.IsPresent) { $Content } else { $($config.content ?? $true) }
        $casePackFlag = if ($SkipDaily.IsPresent) { $false } elseif ($PSBoundParameters.ContainsKey('CasePack')) { [bool]$CasePack } else { $($config.case_pack ?? $true) }
        $complianceFlag = if ($SkipDaily.IsPresent) { $false } elseif ($ComplianceSnapshot.IsPresent) { $ComplianceSnapshot } else { $($config.compliance_snapshot ?? $false) }

        $flags = @{
          verify              = $verifyFlag
          ingest              = $ingestFlag
          connectors          = $Connectors ? $Connectors : $($config.connectors ?? @('telegram'))
          content             = $contentFlag
          content_limit       = $ContentLimit ? $ContentLimit : $($config.content_limit ?? 1)
          content_next        = $ContentNext.IsPresent ? $ContentNext : $($config.content_next ?? $true)
          case_pack           = $casePackFlag
          case_id             = $CaseId ? $CaseId : $($config.case_id)
          compliance_snapshot = $complianceFlag
          snapshot_mode       = $SnapshotMode ? $SnapshotMode : $($config.snapshot_mode ?? 'daily')
          date_from           = $DateFrom ? $DateFrom : $($config.date_from)
          date_to             = $DateTo ? $DateTo : $($config.date_to)
          snapshot_out        = $SnapshotOut ? $SnapshotOut : $($config.snapshot_out ?? 'exports')
          build_statepack     = $BuildStatepack.IsPresent ? $BuildStatepack : $($config.build_statepack ?? $true)
          build_supportpack   = $BuildSupportpack.IsPresent ? $BuildSupportpack : $($config.build_supportpack ?? $false)
          daily_report        = $Daily.IsPresent
          dry_run             = $DryRun.IsPresent
        }

        $steps = @(); $outputs = @(); $errors = @();
        $failureStep = $null
        $failureMessage = $null
        $statepackPath = $null
        $stepsRef = [ref]$steps; $outputsRef = [ref]$outputs; $errorsRef = [ref]$errors

        $venvPython = [System.IO.Path]::GetFullPath((Get-VenvPythonPath -RepoRoot $RepoRoot))
        if (-not (Test-Path -LiteralPath $venvPython)) {
          throw "Repo-local venv python not found: $venvPython. Run: pwsh ./vo3lkr.ps1 verify (or bootstrap)"
        }

        try {
          # Step: verify
          if ($flags.verify) {
            Invoke-Step 'verify' { & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'vo3lkr.ps1') verify -Smoke:$($Smoke.IsPresent) -CI:$($CI.IsPresent) -SkipStatepack } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
          }
          # Step: ingest
          if ($flags.ingest) {
            $conns = ($flags.connectors -join ',')
            Invoke-Step 'ingest' { & $venvPython -m src.ingest --connectors $conns --ssot-root 01_SYSTEM --out output } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
          }
          # Step: content_build
          if ($flags.content) {
            Invoke-Step 'content_build' { & $venvPython -m src.content_build --ssot-root 01_SYSTEM --next --limit $($flags.content_limit) --out output } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
        }
        # Step: case_pack
        if ($flags.case_pack) {
          $effectiveCaseId = $flags.case_id
          if (-not $effectiveCaseId) {
            Write-Host "[WARN] case_pack skipped: no case_id provided (flag or config)" -ForegroundColor Yellow
          }
          else {
            $casepackPath = $null
            Invoke-Step 'case_pack' {
              $outDir = Join-Path $RepoRoot 'output/casepacks'
              $args = @('-m', 'src.case_pack', '--ssot-root', '01_SYSTEM', '--case-id', $effectiveCaseId, '--out', $outDir)
              $cpOut = & $venvPython @args
              if ($LASTEXITCODE -ne 0) { throw "case_pack failed (exit $LASTEXITCODE)" }
              $cpLines = @($cpOut -split "`n")
              $cpPathLine = ($cpLines | Where-Object { $_ -match '^CASEPACK_PATH=' } | Select-Object -First 1)
              if (-not $cpPathLine) { throw "CASEPACK_PATH not reported" }
              $path = $cpPathLine -replace '^CASEPACK_PATH=', '' | ForEach-Object { $_.Trim() }
              if (-not $path) { throw "CASEPACK_PATH empty" }
              if (-not (Test-Path -LiteralPath $path)) { throw "CASEPACK_PATH not found: $path" }
              $casepackPath = $path
              Write-Host "CASEPACK_PATH=$path" -ForegroundColor Cyan
              $cpOut
            } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
          }
        }
          # Step: compliance_snapshot
          if ($flags.compliance_snapshot) {
            $snapArgs = @('--ssot-root', '01_SYSTEM', '--out', $flags.snapshot_out)
            if ($flags.case_id) { $snapArgs += @('--case-id', $flags.case_id) }
            if ($flags.date_from) { $snapArgs += @('--date-from', $flags.date_from) }
            if ($flags.date_to) { $snapArgs += @('--date-to', $flags.date_to) }
            Invoke-Step 'compliance_snapshot' { & $venvPython -m src.compliance_snapshot @snapArgs } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
          }
          # Step: statepack
          if ($flags.build_statepack) {
            $statepackPathRef = [ref]$statepackPath
            Invoke-Step 'statepack' {
              $spPath = (& pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'tools\make_repo_root_zip.ps1') -OutDir exports -Prefix 'VO3LK3R_STATEPACK' | Select-Object -Last 1)
              if ($spPath) { $spPath = $spPath.Trim() }
              if (-not $spPath) { throw "Statepack path missing (no output from make_repo_root_zip.ps1)" }
              if (-not (Test-Path -LiteralPath $spPath)) { throw "Statepack path not found: $spPath" }
              $statepackPathRef.Value = $spPath

              Write-Host "STATEPACK_PATH=$spPath" -ForegroundColor Cyan

              # Optional metadata file for machine reads
              try {
                Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction SilentlyContinue | Out-Null
                $zipItem = Get-Item -LiteralPath $spPath
                $zipObj = [System.IO.Compression.ZipFile]::OpenRead($spPath)
                $entryCount = $zipObj.Entries.Count
                $zipObj.Dispose()

                $meta = [pscustomobject]@{
                  path    = $spPath
                  bytes   = $zipItem.Length
                  entries = $entryCount
                  ts      = (Get-Date).ToString('o')
                }
                $metaPath = Join-Path $RepoRoot 'output/statepack_last.json'
                $metaDir = Split-Path -Parent $metaPath
                if (-not (Test-Path -LiteralPath $metaDir)) { New-Item -ItemType Directory -Path $metaDir -Force | Out-Null }
                $meta | ConvertTo-Json | Set-Content -LiteralPath $metaPath -Encoding UTF8
                Write-Host "[STATEPACK] entries=$entryCount bytes=$($zipItem.Length) meta=$metaPath" -ForegroundColor Cyan
              }
              catch {
                Write-Host "[WARN] Failed to write statepack meta: $($_.Exception.Message)" -ForegroundColor Yellow
              }

              $spPath
            } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
          }
          # Step: supportpack
          if ($flags.build_supportpack) {
            Invoke-Step 'supportpack' { & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'tools\supportpack.ps1') -Verify:$false -Smoke:$false -BuildStatepack:$false } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
          }
          # Step: daily report
          if ($flags.daily_report) {
            Invoke-Step 'daily' {
              $dailyOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'tools\daily_run.ps1')
              $dailyLines = @($dailyOut -split "`n")
              $dailyPathLine = $dailyLines | Where-Object { $_ -match '^DAILY_REPORT_PATH=' } | Select-Object -First 1
              if ($dailyPathLine) {
                Write-Host $dailyPathLine -ForegroundColor Cyan
              }
              $dailyOut
            } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run
          }
        }
        catch {
          if (-not $failureStep) { $failureStep = 'autopilot' }
          if (-not $failureMessage) { $failureMessage = $_.Exception.Message }
        }

        # Write summary and log
        $finishedAt = Get-Date
        $summary = [pscustomobject]@{
          started_at    = $stamp
          finished_at   = $finishedAt.ToString('o')
          git_commit    = (git rev-parse HEAD 2>$null)
          steps         = $steps
          outputs       = $outputs
          errors        = $errors
          autopilot_dir = $autopilotDir
          lock_file     = $lockFile
          config        = $flags
        }
        $summaryPath = Join-Path $autopilotDir 'AUTOPILOT_SUMMARY.json'
        $logPath = Join-Path $autopilotDir 'autopilot.log'
        $summary | ConvertTo-Json -Depth 30 | Set-Content $summaryPath -Encoding UTF8
        $steps | Out-String | Set-Content $logPath -Encoding UTF8
        # Write manifest/sha for summary
        $manifest = @{ path = $summaryPath; sha256 = (Get-FileHash $summaryPath -Algorithm SHA256).Hash; bytes = (Get-Item $summaryPath).Length; created_at = $finishedAt.ToString('o'); kind = 'autopilot_summary' }
        $manifestPath = Join-Path $autopilotDir 'AUTOPILOT_SUMMARY.manifest.json'
        $manifest | ConvertTo-Json | Set-Content $manifestPath -Encoding UTF8
        $shaPath = Join-Path $autopilotDir 'AUTOPILOT_SUMMARY.manifest.sha256'
        (Get-FileHash $manifestPath -Algorithm SHA256).Hash | Set-Content $shaPath -Encoding UTF8

        Write-Host "[OK] Autopilot summary written: $summaryPath" -ForegroundColor Green
        Write-Host "[OK] Autopilot log written: $logPath" -ForegroundColor Green
        Write-Host "[OK] Autopilot manifest written: $manifestPath" -ForegroundColor Green


        $stepsList = @($stepsRef.Value)
        $errorsList = @($errorsRef.Value)

        # Determine overall exit code (0 = success).
        $exitCode = 0
        if ($flags.dry_run) {
          $exitCode = 0
        }
        elseif ($errorsList.Count -gt 0) {
          $exitCode = 1
        }
        elseif (($stepsList | Where-Object { $_.status -eq 'fail' }).Count -gt 0) {
          $exitCode = 1
        }
        elseif ($stepsList.Count -eq 0) {
          $exitCode = 1
          if (-not $failureMessage) { $failureMessage = "No steps executed." }
        }

        if (-not $failureStep -and $errorsList.Count -gt 0) { $failureStep = $errorsList[0].step }
        if (-not $failureMessage -and $errorsList.Count -gt 0) { $failureMessage = $errorsList[0].error }

        $verifyStep = $stepsList | Where-Object { $_.name -eq 'verify' } | Select-Object -First 1
        $verifyRan = $null -ne $verifyStep
        $verifyOk = $verifyStep -and @('ok', 'dryrun') -contains $verifyStep.status

        $dailySteps = $stepsList | Where-Object { $_.name -in @('ingest', 'content_build', 'case_pack', 'compliance_snapshot') }
        $dailyRan = $dailySteps.Count -gt 0
        $dailyOk = $dailyRan -and (($dailySteps | Where-Object { $_.status -eq 'fail' }).Count -eq 0)

        $statepackStep = $stepsList | Where-Object { $_.name -eq 'statepack' } | Select-Object -First 1
        $statepackRan = $null -ne $statepackStep
        $statepackOk = $statepackStep -and @('ok', 'dryrun') -contains $statepackStep.status

        $verifyExit = $null
        if ($verifyRan) { $verifyExit = if ($verifyOk) { 0 } else { 1 } }

        $dailyExit = $null
        if ($dailyRan) { $dailyExit = if ($dailyOk) { 0 } else { 1 } }

        $statepackExit = $null
        if ($statepackRan) { $statepackExit = if ($statepackOk) { 0 } else { 1 } }

        if ($exitCode -ne 0) {
          if (-not $failureStep) { $failureStep = 'unknown' }
          if (-not $failureMessage) { $failureMessage = 'unknown error' }
          Write-Host "AUTOPILOT_FAIL_STEP=$failureStep" -ForegroundColor Yellow
          Write-Host "AUTOPILOT_FAIL_CODE=$exitCode" -ForegroundColor Yellow
          try {
            $supportPackPath = New-SupportPack -RepoRoot $RepoRoot -RunId $runId -FailureStep $failureStep -ErrorMessage $failureMessage -ExitCode $exitCode -StatepackPath $statepackPath -AutopilotDir $autopilotDir
            if ($supportPackPath) { Write-Host "SUPPORTPACK_PATH=$supportPackPath" -ForegroundColor Yellow }
          }
          catch {
            Write-Host "[WARN] Failed to build supportpack: $($_.Exception.Message)" -ForegroundColor Yellow
          }
        }

        # Print summary and exit
        $status = if ($exitCode -eq 0) { 'ok' } else { 'fail' }
        $outAbs = ''
        $ssotAbs = ''
        $configAbs = ''
        $templateAbs = ''
        $statepackOutAbs = ''
        if ($paths) {
          $outAbs = ($paths.out_abs ?? '')
          $ssotAbs = ($paths.ssot_root_abs ?? '')
          $configAbs = ($paths.config_abs ?? '')
          $templateAbs = ($paths.template_abs ?? '')
          $statepackOutAbs = ($paths.statepack_out_abs ?? '')
        }

        $dailyFolder = ''
        if ($outAbs) {
          $candidateDailyFolder = [System.IO.Path]::GetFullPath((Join-Path $outAbs $dateStr))
          if (Test-Path -LiteralPath $candidateDailyFolder) {
            $dailyFolder = $candidateDailyFolder
          }
        }

        $summary = [pscustomobject]@{
          autopilot_version = 1
          status            = $status
          timestamp         = $stamp
          date              = $dateStr
          failure_step      = ($failureStep ?? '')
          failure_message   = ($failureMessage ?? '')
          verify_ran        = [bool]$verifyRan
          verify_ok         = [bool]$verifyOk
          daily_ran         = [bool]$dailyRan
          daily_ok          = [bool]$dailyOk
          statepack_ran     = [bool]$statepackRan
          statepack_ok      = [bool]$statepackOk
          paths             = [pscustomobject]@{
            repo_root     = $RepoRoot
            vo3lkr_home   = ($autoHome ?? '')
            out           = $outAbs
            ssot_root     = $ssotAbs
            config        = $configAbs
            template      = $templateAbs
            daily_dir     = $dailyFolder
            digest        = ($dailyDigestPath ?? '')
            statepack     = ($statepackPath ?? '')
            statepack_out = $statepackOutAbs
          }
          exit_codes        = [pscustomobject]@{
            verify    = $verifyExit
            daily     = $dailyExit
            statepack = $statepackExit
            autopilot = $exitCode
          }
          config            = [pscustomobject]@{
            ensured = ($cfgEnsure?.ensured ?? $false)
            action  = ($cfgEnsure?.action ?? '')
          }
          duration_seconds  = [Math]::Round(($finishedAt - $startedAt).TotalSeconds, 3)
        }

        try {
          $written = Write-AutopilotSummary -RepoRoot $RepoRoot -Summary $summary -FileStamp $fileStamp
        }
        catch {
          Write-Host "[WARN] Failed to write autopilot summary files: $($_.Exception.Message)" -ForegroundColor Yellow
        }

        $summaryPath = ($written?.json_ts ?? '')
        if (-not $summaryPath) {
          try {
            $outDir = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output'))
            $latest = Get-ChildItem -LiteralPath $outDir -Filter 'AUTOPILOT_SUMMARY_*.json' -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime | Select-Object -Last 1
            if ($latest) { $summaryPath = $latest.FullName }
          }
          catch {
            # ignore
          }
        }

        $statepackPretty = '(not requested)'
        if ($flags.build_statepack) {
          $statepackPretty = if ($statepackPath) { $statepackPath } else { '(failed)' }
        }

        $dailyPretty = if ($SkipDaily) {
          'skipped'
        }
        elseif (-not $dailyRan) {
          'not run'
        }
        elseif ($dailyOk) {
          'ok'
        }
        else {
          'fail'
        }

        $verifyPretty = if ($Verify) {
          if ($SkipVerify) {
            'skipped'
          }
          elseif (-not $verifyRan) {
            'not run'
          }
          elseif ($verifyOk) {
            'ok'
          }
          else {
            'fail'
          }
        }
        else {
          'not requested'
        }

        Write-Host ""
        Write-Host "=== AUTOPILOT RESULT ===" -ForegroundColor Cyan
        Write-Host ("Autopilot: {0}" -f ($status.ToUpperInvariant())) -ForegroundColor Cyan
        Write-Host ("Verify:    {0}" -f $verifyPretty) -ForegroundColor Cyan
        Write-Host ("Daily:     {0}" -f $dailyPretty) -ForegroundColor Cyan
        Write-Host ("Digest:    {0}" -f ($dailyDigestPath ?? '')) -ForegroundColor Cyan
        Write-Host ("Summary:   {0}" -f ($summaryPath ?? '')) -ForegroundColor Cyan
        Write-Host ("Statepack: {0}" -f $statepackPretty) -ForegroundColor Cyan

        if ($exitCode -ne 0) {
          Write-Host ("Failure:   {0}: {1}" -f ($failureStep ?? ''), ($failureMessage ?? '')) -ForegroundColor Yellow
        }

        if ($Json) {
          try {
            Write-Output ($summary | ConvertTo-Json -Depth 30 -Compress)
          }
          catch {
            Write-Output "{}"
          }
        }

        if ($exitCode -ne 0) {
          exit $exitCode
        }
        exit 0
      }
      finally {
        if (Test-Path $lockFile) { Remove-Item $lockFile -Force }
      }
    }
    finally {
      $finishedAt = Get-Date
      $status = if ($exitCode -eq 0) { 'ok' } else { 'fail' }

      $outAbs = ''
      $ssotAbs = ''
      $configAbs = ''
      $templateAbs = ''
      $statepackOutAbs = ''
      if ($paths) {
        $outAbs = ($paths.out_abs ?? '')
        $ssotAbs = ($paths.ssot_root_abs ?? '')
        $configAbs = ($paths.config_abs ?? '')
        $templateAbs = ($paths.template_abs ?? '')
        $statepackOutAbs = ($paths.statepack_out_abs ?? '')
      }

      $dailyFolder = ''
      if ($outAbs) {
        $candidateDailyFolder = [System.IO.Path]::GetFullPath((Join-Path $outAbs $dateStr))
        if (Test-Path -LiteralPath $candidateDailyFolder) {
          $dailyFolder = $candidateDailyFolder
        }
      }

      $summary = [pscustomobject]@{
        autopilot_version = 1
        status            = $status
        timestamp         = $stamp
        date              = $dateStr
        failure_step      = ($failureStep ?? '')
        failure_message   = ($failureMessage ?? '')
        verify_ran        = [bool]$verifyRan
        verify_ok         = [bool]$verifyOk
        daily_ran         = [bool]$dailyRan
        daily_ok          = [bool]$dailyOk
        statepack_ran     = [bool]$statepackRan
        statepack_ok      = [bool]$statepackOk
        paths             = [pscustomobject]@{
          repo_root     = $RepoRoot
          vo3lkr_home   = ($autoHome ?? '')
          out           = $outAbs
          ssot_root     = $ssotAbs
          config        = $configAbs
          template      = $templateAbs
          daily_dir     = $dailyFolder
          digest        = ($dailyDigestPath ?? '')
          statepack     = ($statepackPath ?? '')
          statepack_out = $statepackOutAbs
        }
        exit_codes        = [pscustomobject]@{
          verify    = $verifyExit
          daily     = $dailyExit
          statepack = $statepackExit
          autopilot = $exitCode
        }
        config            = [pscustomobject]@{
          ensured = ($cfgEnsure?.ensured ?? $false)
          action  = ($cfgEnsure?.action ?? '')
        }
        duration_seconds  = [Math]::Round(($finishedAt - $startedAt).TotalSeconds, 3)
      }

      try {
        $written = Write-AutopilotSummary -RepoRoot $RepoRoot -Summary $summary -FileStamp $fileStamp
      }
      catch {
        Write-Host "[WARN] Failed to write autopilot summary files: $($_.Exception.Message)" -ForegroundColor Yellow
      }

      $summaryPath = ($written?.json_ts ?? '')
      if (-not $summaryPath) {
        try {
          $outDir = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output'))
          $latest = Get-ChildItem -LiteralPath $outDir -Filter 'AUTOPILOT_SUMMARY_*.json' -ErrorAction SilentlyContinue |
          Sort-Object LastWriteTime | Select-Object -Last 1
          if ($latest) { $summaryPath = $latest.FullName }
        }
        catch {
          # ignore
        }
      }

      $statepackPretty = '(not requested)'
      if ($flags.build_statepack) {
        $statepackPretty = if ($statepackPath) { $statepackPath } else { '(failed)' }
      }

      $dailyPretty = if ($SkipDaily) {
        'skipped'
      }
      elseif (-not $dailyRan) {
        'not run'
      }
      elseif ($dailyOk) {
        'ok'
      }
      else {
        'fail'
      }

      $verifyPretty = if ($Verify) {
        if ($SkipVerify) {
          'skipped'
        }
        elseif (-not $verifyRan) {
          'not run'
        }
        elseif ($verifyOk) {
          'ok'
        }
        else {
          'fail'
        }
      }
      else {
        'not requested'
      }

      Write-Host ""
      Write-Host "=== AUTOPILOT RESULT ===" -ForegroundColor Cyan
      Write-Host ("Autopilot: {0}" -f ($status.ToUpperInvariant())) -ForegroundColor Cyan
      Write-Host ("Verify:    {0}" -f $verifyPretty) -ForegroundColor Cyan
      Write-Host ("Daily:     {0}" -f $dailyPretty) -ForegroundColor Cyan
      Write-Host ("Digest:    {0}" -f ($dailyDigestPath ?? '')) -ForegroundColor Cyan
      Write-Host ("Summary:   {0}" -f ($summaryPath ?? '')) -ForegroundColor Cyan
      Write-Host ("Statepack: {0}" -f $statepackPretty) -ForegroundColor Cyan

      if ($exitCode -ne 0) {
        Write-Host ("Failure:   {0}: {1}" -f ($failureStep ?? ''), ($failureMessage ?? '')) -ForegroundColor Yellow
      }

      if ($Json) {
        try {
          Write-Output ($summary | ConvertTo-Json -Depth 30 -Compress)
        }
        catch {
          Write-Output "{}"
        }
      }
    }

    if ($exitCode -ne 0) {
      exit $exitCode
    }
    exit 0
  }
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
    Write-Host "  pwsh ./vo3lkr.ps1 verify [-CI] [-SkipVenv|-SkipDeps|-SkipCompile|-SkipTests|-SkipAudit|-SkipStatepack] [-Input data/input.txt] [-Out output] [-StatepackOut exports] [-StatepackPrefix VO3LK3R_STATEPACK]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 autopilot [-Verify] [-SkipVerify] [-SkipDaily] [-Statepack] [-SkipStatepack] [-Date YYYY-MM-DD] [-Config <path>] [-SsoTRoot <path>] [-Out <path>] [-Reprocess] [-Limit <n>] [-Only <msg_id>] [-NoDigest] [-Json]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 paths" -ForegroundColor Cyan
  }
}


