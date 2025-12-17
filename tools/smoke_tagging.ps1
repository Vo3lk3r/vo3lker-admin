$ErrorActionPreference = 'Stop'

function Fail([string]$Message) {
  Write-Host "[SMOKE][FAIL] $Message" -ForegroundColor Red
  exit 1
}

$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
  Fail "Python venv not found at: $py"
}

$inbox = Join-Path $root 'data\inbox\telegram'
$outbox = Join-Path $root 'data\outbox\telegram'
$ssotRoot = Join-Path $root 'output\ssot_smoke'
$summaryPath = Join-Path $root 'output\SMOKE_SUMMARY.json'

New-Item -ItemType Directory -Force -Path $inbox | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $root 'output') | Out-Null
New-Item -ItemType Directory -Force -Path $ssotRoot | Out-Null

$msgs = @(
  @{ id = 'msg_smoke_001'; body = @"
#LEGAL #NEW
FROM: telegram
CASE_ID: msg_smoke_001
SUBJECT: smoke message 001
AUTHORITY: Jobcenter

Smoke message 001
"@; attach = $null
  },
  @{ id = 'msg_smoke_001_b_update'; body = @"
#LEGAL #UPDATE
FROM: telegram
ID: msg_smoke_001
AUTHORITY: Agentur

Smoke update 001
"@; attach = $null
  },
  @{ id = 'msg_smoke_001_c_close'; body = @"
#LEGAL #CLOSE
FROM: telegram
ID: msg_smoke_001

Smoke close 001
"@; attach = $null
  },
  @{ id = 'msg_smoke_002'; body = @"
#LEGAL #NEW
FROM: telegram
CASE_ID: msg_smoke_002
SUBJECT: smoke message 002

Smoke message 002
"@; attach = $null
  },
  @{ id = 'msg_smoke_003'; body = @"
#LEGAL #NEW
FROM: telegram
CASE_ID: msg_smoke_003
SUBJECT: smoke message 003

Smoke message 003
"@; attach = @{ name = 'msg_smoke_003__attach_01.txt'; content = "Attachment content for smoke 003" }
  }
)

foreach ($m in $msgs) {
  $msgPath = Join-Path $inbox ($m.id + '.txt')
  Set-Content -LiteralPath $msgPath -Value $m.body -Encoding utf8
  if ($null -ne $m.attach) {
    $aPath = Join-Path $inbox $m.attach.name
    Set-Content -LiteralPath $aPath -Value $m.attach.content -Encoding utf8
  }
}

Write-Host "[SMOKE] Running ingest..." -ForegroundColor Cyan
& $py -m src.ingest --connectors telegram --no-zip --ssot-root $ssotRoot

$results = @()
$okCount = 0

foreach ($m in $msgs) {
  $msgOut = Join-Path $outbox $m.id
  if (-not (Test-Path $msgOut)) {
    Fail "Missing outbox dir: $msgOut"
  }

  $manifestPath = Join-Path $msgOut 'response.manifest.json'
  if (-not (Test-Path $manifestPath)) {
    Fail "Missing manifest: $manifestPath"
  }

  $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding utf8 | ConvertFrom-Json

  $attachments = @()
  if ($null -ne $manifest.context -and $null -ne $manifest.context.attachments) {
    $attachments = @($manifest.context.attachments)
  }

  $ssotOk = $true
  $ssot = $null
  if ($null -ne $manifest.context -and $null -ne $manifest.context.ssot) {
    $ssot = $manifest.context.ssot
  }

  $attachOk = $true
  $attachDetails = @()
  foreach ($a in $attachments) {
    $sha = [string]$a.sha256
    if ($sha.Length -ne 64 -or $sha -notmatch '^[0-9a-f]{64}$') {
      $attachOk = $false
    }
    $attachDetails += @{
      name   = [string]$a.name
      path   = [string]$a.path
      exists = [bool]$a.exists
      sha256 = $sha
    }
  }

  if ($null -ne $m.attach -and $attachments.Count -lt 1) {
    $attachOk = $false
  }

  if ($m.id -like '*_b_update' -or $m.id -like '*_c_close') {
    if ($null -eq $ssot) {
      $ssotOk = $false
    }
    else {
      $op = [string]$ssot.operation
      if ($m.id -like '*_b_update' -and $op -ne 'update') { $ssotOk = $false }
      if ($m.id -like '*_c_close' -and $op -ne 'close') { $ssotOk = $false }

      $before = [string]$ssot.before.sha256
      $after = [string]$ssot.after.sha256
      if ($before.Length -ne 64 -or $before -notmatch '^[0-9a-f]{64}$') { $ssotOk = $false }
      if ($after.Length -ne 64 -or $after -notmatch '^[0-9a-f]{64}$') { $ssotOk = $false }
    }
  }

  $markerPath = Join-Path $msgOut '.processed.json'
  $markerOk = Test-Path $markerPath

  $results += @{
    message_id              = $m.id
    outbox_dir              = $msgOut
    manifest                = $manifestPath
    processed_marker        = $markerPath
    processed_marker_exists = $markerOk
    attachments_ok          = $attachOk
    attachments             = $attachDetails
    ssot_ok                 = $ssotOk
    ssot                    = $ssot
  }

  if (-not $markerOk) { Fail "Missing processed marker: $markerPath" }
  if (-not $attachOk) { Fail "Attachment validation failed for: $($m.id)" }
  if (-not $ssotOk) { Fail "SSOT evidence validation failed for: $($m.id)" }
  $okCount += 1
}

$summary = @{
  schema_version = '1.0'
  ran_at         = (Get-Date).ToString('o')
  repo_root      = [string]$root
  python         = [string]$py
  ssot_root      = [string]$ssotRoot
  inbox          = [string]$inbox
  outbox         = [string]$outbox
  message_count  = $msgs.Count
  ok_count       = $okCount
  results        = $results
}

$summaryJson = $summary | ConvertTo-Json -Depth 10
Set-Content -LiteralPath $summaryPath -Value $summaryJson -Encoding utf8
Write-Host "[SMOKE][OK] Wrote summary: $summaryPath" -ForegroundColor Green
exit 0
