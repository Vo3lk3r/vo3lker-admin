$ErrorActionPreference = 'Stop'

function Fail([string]$Message) {
  Write-Host "[SMOKE][FAIL] $Message" -ForegroundColor Red
  exit 1
}

$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
  Fail "Python venv not found at: $py. Run: pwsh ./vo3lkr.ps1 verify"
}

New-Item -ItemType Directory -Force -Path (Join-Path $root 'output') | Out-Null

# Deterministic sandbox paths (do not touch data/inbox or data/outbox)
$inbox = Join-Path $root 'output\_smoke_inbox\telegram'
$outbox = Join-Path $root 'output\_smoke_outbox\telegram'
$ssotRoot = Join-Path $root 'output\_smoke_ssot'
$summaryPath = Join-Path $root 'output\SMOKE_SUMMARY.json'

function Reset-Sandbox {
  foreach ($p in @(
      (Join-Path $root 'output\_smoke_inbox'),
      (Join-Path $root 'output\_smoke_outbox'),
      (Join-Path $root 'output\_smoke_ssot')
    )) {
    if (Test-Path -LiteralPath $p) {
      try { Remove-Item -LiteralPath $p -Recurse -Force } catch { }
    }
  }
  New-Item -ItemType Directory -Force -Path $inbox | Out-Null
  New-Item -ItemType Directory -Force -Path $outbox | Out-Null
  New-Item -ItemType Directory -Force -Path $ssotRoot | Out-Null
}

function Assert([bool]$Cond, [string]$Message) {
  if (-not $Cond) { throw $Message }
}

$msgs = @(
  @{ id = 'msg_smoke_001'; body = @"
#CONTENT #NEW
FROM: telegram
ID: msg_smoke_001
SUBJECT: smoke content 001

Smoke content 001
"@; attach = $null 
  },
  @{ id = 'msg_smoke_002'; body = @"
#LEGAL #NEW
FROM: telegram
CASE_ID: msg_smoke_002
AUTHORITY: Jobcenter
SUBJECT: smoke legal 002

Smoke legal 002
"@; attach = $null 
  },
  @{ id = 'msg_smoke_003'; body = @"
#LEGAL #NEW
FROM: telegram
CASE_ID: msg_smoke_003
AUTHORITY: Jobcenter
SUBJECT: smoke legal 003 + attachment

Smoke legal 003
"@; attach = @{ name = 'msg_smoke_003__attach_01.txt'; content = 'Attachment content for smoke 003' } 
  }
)

$startedAt = Get-Date
$results = @()
$ok = $false

try {
  Reset-Sandbox

  foreach ($m in $msgs) {
    $msgPath = Join-Path $inbox ($m.id + '.txt')
    Set-Content -LiteralPath $msgPath -Value $m.body -Encoding utf8
    if ($null -ne $m.attach) {
      $aPath = Join-Path $inbox $m.attach.name
      Set-Content -LiteralPath $aPath -Value $m.attach.content -Encoding utf8
    }
  }

  Write-Host "[SMOKE] Running ingest..." -ForegroundColor Cyan
  & $py -m src.ingest --source telegram --inbox 'output/_smoke_inbox/telegram' --outbox 'output/_smoke_outbox/telegram' --ssot-root 'output/_smoke_ssot' --no-zip | Out-Host

  foreach ($m in $msgs) {
    $msgOut = Join-Path $outbox $m.id
    Assert (Test-Path -LiteralPath $msgOut) "Missing outbox dir: $msgOut"

    $manifestPath = Join-Path $msgOut 'response.manifest.json'
    Assert (Test-Path -LiteralPath $manifestPath) "Missing manifest: $manifestPath"

    $markerPath = Join-Path $msgOut '.processed.json'
    Assert (Test-Path -LiteralPath $markerPath) "Missing processed marker: $markerPath"

    $manifestText = Get-Content -LiteralPath $manifestPath -Raw -Encoding utf8
    $manifest = $manifestText | ConvertFrom-Json

    # Default mode is privacy-safe: do not leak absolute paths.
    Assert (-not ($manifestText -match '"path_abs"\s*:\s*"[A-Za-z]:\\')) "Absolute paths leaked (path_abs) in: $manifestPath"

    $attachments = @()
    if ($null -ne $manifest.context -and $null -ne $manifest.context.attachments) {
      $attachments = @($manifest.context.attachments)
    }

    $attachOk = $true
    if ($null -ne $m.attach) {
      $want = $m.attach.name
      $row = ($attachments | Where-Object { $_.name -eq $want -and $_.exists -eq $true } | Select-Object -First 1)
      if ($null -eq $row) { $attachOk = $false }
      else {
        $sha = ([string]$row.sha256).Trim()
        $bytes = $row.bytes
        $pr = ([string]$row.path_rel).Trim()
        $bytesInt = 0
        try { $bytesInt = [int64]$bytes } catch { $bytesInt = 0 }

        if ($sha -notmatch '^[0-9a-f]{64}$') { $attachOk = $false }
        if (-not ($bytesInt -gt 0)) { $attachOk = $false }
        if (-not $pr) { $attachOk = $false }
        if ($row.PSObject.Properties.Name -contains 'path_abs') {
          $pa = ([string]$row.path_abs).Trim()
          if ($pa) { $attachOk = $false }
        }
      }
    }

    $results += @{
      message_id       = $m.id
      outbox_dir       = [string]$msgOut
      manifest         = [string]$manifestPath
      processed_marker = [string]$markerPath
      attachments_ok   = $attachOk
    }

    if (-not $attachOk) { Fail "Attachment validation failed for: $($m.id)" }
  }

  # Validate SSOT rows exist
  $legalReg = Join-Path $ssotRoot 'registers\legal_cases.csv'
  $contentReg = Join-Path $ssotRoot 'registers\content_queue.csv'
  Assert (Test-Path -LiteralPath $legalReg) "Missing SSOT register: $legalReg"
  Assert (Test-Path -LiteralPath $contentReg) "Missing SSOT register: $contentReg"

  $legalRows = @(Import-Csv -LiteralPath $legalReg)
  Assert (($legalRows | Where-Object { $_.id -eq 'msg_smoke_002' }).Count -eq 1) 'Expected exactly one legal row for msg_smoke_002'
  Assert (($legalRows | Where-Object { $_.id -eq 'msg_smoke_003' }).Count -eq 1) 'Expected exactly one legal row for msg_smoke_003'

  $contentRows = @(Import-Csv -LiteralPath $contentReg)
  Assert (($contentRows | Where-Object { $_.id -eq 'msg_smoke_001' }).Count -eq 1) 'Expected exactly one content row for msg_smoke_001'

  $ok = $true
}
catch {
  $results += @{ error = $_.Exception.Message }
  $ok = $false
}

$summary = @{
  schema_version   = '1.0'
  ran_at           = (Get-Date).ToString('o')
  ok               = $ok
  repo_root        = [string]$root
  python           = [string]$py
  ssot_root        = [string]$ssotRoot
  inbox            = [string]$inbox
  outbox           = [string]$outbox
  message_count    = $msgs.Count
  results          = $results
  duration_seconds = [Math]::Round(((Get-Date) - $startedAt).TotalSeconds, 3)
}

$summaryJson = $summary | ConvertTo-Json -Depth 10
Set-Content -LiteralPath $summaryPath -Value $summaryJson -Encoding utf8

if ($ok) {
  Write-Host "[SMOKE][OK] Wrote summary: $summaryPath" -ForegroundColor Green
  exit 0
}

Write-Host "[SMOKE][FAIL] Wrote summary: $summaryPath" -ForegroundColor Red
exit 1
