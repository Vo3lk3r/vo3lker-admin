
function Get-RepoRoot {
  param([string]$ScriptRoot)
  # Assuming vo3lkr.ps1 is in root
  return $ScriptRoot
}

function Resolve-Vo3lkrRoot {
  param([string]$RepoRoot)
  return $RepoRoot
}

function Assert-Vo3lkrRootOrExplain {
  param($RepoRoot, $DetectedVo3lkrRoot)
  # No-op for now
}

function New-DirectoryIfMissing {
  param([string]$Path)
  if (-not (Test-Path $Path)) {
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
  }
}

function Format-PathSummary {
  param($Path)
  return $Path
}

function Invoke-ExternalOrThrow {
  param($Command, $ExeArgs)
  & $Command @ExeArgs
  if ($LASTEXITCODE -ne 0) {
    throw "Command failed: $Command $ExeArgs"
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

function Assert-SsotRegistersStrict {
  param(
    [Parameter(Mandatory = $true)][string]$SsotRoot,
    [Parameter(Mandatory = $true)][string]$Label,
    [Parameter(Mandatory = $true)][object]$FolderSpec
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

function Write-TextFileWithBackup {
  param($Path, $Content)
  $Content | Set-Content -Path $Path
}

function Write-TextFile {
  param($Path, $Content)
  $Content | Set-Content -Path $Path
}

function New-SupportPack {
  param($RepoRoot, $Out)
  Write-Host "Support pack creation stubbed."
}

function Get-VenvPythonPath {
  param($RepoRoot)
  # Try to find python
  if (Get-Command python -ErrorAction SilentlyContinue) {
    return "python"
  }
  $venvPath = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  if (Test-Path $venvPath) {
    return $venvPath
  }
  throw "Python not found."
}

function Sync-SsotBaselineIfMissing {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$SsotRoot,
    [Parameter(Mandatory = $true)][object]$FolderSpec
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

Export-ModuleMember -Function *
