[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [int]$WarnDiskFreeGB = 100,
  [double]$WarnMemoryAvailableGB = 4.0,
  [int]$LogRetentionDays = 30,
  [switch]$Strict,
  [switch]$RequireCleanWorktree,
  [switch]$EnableOptionalProcessChecks,
  [switch]$EnableServiceAllowlistChecks,
  [switch]$ArchiveOldRuns,
  [switch]$SelfTest,
  [int]$DuplicateMinMB = 100
)

$ErrorActionPreference = 'Stop'
$start = Get-Date
if ($env:VO3LKR_HEALTHCHECK_RETENTION_DAYS -match '^\d+$') { $LogRetentionDays = [int]$env:VO3LKR_HEALTHCHECK_RETENTION_DAYS }

$outputRoot = Join-Path $Workspace 'output\task_logs\healthcheck'
$configPath = Join-Path $PSScriptRoot 'healthcheck.config.json'
$schemaPath = Join-Path $PSScriptRoot 'report.schema.json'
$baseScript = Join-Path $PSScriptRoot 'healthcheck.ps1'

function Parse-KeyVals([string[]]$lines) {
  $map = @{}
  foreach ($l in $lines) {
    if ($l -match '^(\w+)=(.+)$') { $map[$matches[1]] = $matches[2] }
  }
  return $map
}
function Redact-RemoteUrl([string]$url) {
  if ([string]::IsNullOrWhiteSpace($url)) { return $url }
  return ($url -replace '://[^/@\s]+@', '://[REDACTED]@')
}
function Test-Utf8Bom([string]$Path) {
  $b = [System.IO.File]::ReadAllBytes($Path)
  if ($b.Length -lt 3) { return $false }
  return ($b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF)
}
function Add-Check([System.Collections.Generic.List[object]]$list,[string]$name,[string]$status,[string]$message) {
  $list.Add([ordered]@{ name=$name; status=$status; message=$message }) | Out-Null
}

if ($SelfTest) {
  $self = [ordered]@{ generated_at=(Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK'); parser_ok=$false; schema_ok=$false; parser_errors=0; schema_error=$null }
  $t=$null;$e=$null
  [System.Management.Automation.Language.Parser]::ParseFile($baseScript,[ref]$t,[ref]$e) | Out-Null
  $self.parser_errors=@($e).Count
  $self.parser_ok=($self.parser_errors -eq 0)
  if (Test-Path -LiteralPath $schemaPath) {
    $sample=[ordered]@{ schema_version='1.0.0'; generated_at='x'; workspace='x'; run_id='x'; run_dir='x'; checks=@(); disk=@{}; tools=@{}; openssh=@{}; system=@{}; summary=@{pass=0;warn=0;fail=0;exit_code=0}; exit_code_policy=@{pass=0;warning=1;failure=2} }
    try { $self.schema_ok = (($sample|ConvertTo-Json -Depth 5) | Test-Json -SchemaFile $schemaPath) } catch { $self.schema_error=$_.Exception.Message }
  }
  New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
  $selfPath = Join-Path $outputRoot 'selftest_latest.json'
  $self | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $selfPath -Encoding UTF8
  Write-Output "SELFTEST_JSON=$selfPath"
  Write-Output "PARSER_OK=$($self.parser_ok)"
  Write-Output "SCHEMA_OK=$($self.schema_ok)"
  if ($self.parser_ok -and $self.schema_ok) { exit 0 } else { exit 2 }
}

New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
$baseOut = & $baseScript -Workspace $Workspace -WarnDiskFreeGB $WarnDiskFreeGB -WarnMemoryAvailableGB $WarnMemoryAvailableGB -LogRetentionDays $LogRetentionDays 2>&1
$baseExit = $LASTEXITCODE
$kv = Parse-KeyVals -lines @($baseOut | ForEach-Object { $_.ToString() })
if (-not $kv.ContainsKey('RUN_DIR') -or -not $kv.ContainsKey('REPORT_JSON')) { throw 'Base healthcheck did not return expected output keys.' }
$runDir = $kv['RUN_DIR']
$reportPath = $kv['REPORT_JSON']
$report = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json -Depth 16
$checks = New-Object System.Collections.Generic.List[object]
foreach ($c in $report.checks) { $checks.Add([ordered]@{ name=$c.name; status=$c.status; message=$c.message }) | Out-Null }

# 1) ensure .gitignore coverage
$gitignorePath = Join-Path $Workspace '.gitignore'
$requiredIgnore = @('output/','output/task_logs/','output/task_logs/healthcheck/')
if (-not (Test-Path -LiteralPath $gitignorePath)) { Set-Content -LiteralPath $gitignorePath -Value "# Vo3lk3r healthcheck ignores`n" -Encoding UTF8 }
$gi = Get-Content -LiteralPath $gitignorePath
$added = @()
foreach ($pat in $requiredIgnore) { if ($gi -notcontains $pat) { Add-Content -LiteralPath $gitignorePath -Value $pat; $added += $pat } }
if (@($added).Count -gt 0) { Add-Check $checks 'gitignore_output_autofix' 'pass' ('Added ignore patterns: ' + ($added -join ', ')) } else { Add-Check $checks 'gitignore_output_autofix' 'pass' 'Ignore patterns already present.' }

# 2,3) clean worktree + strict mode
$gitUncommitted = $null
$gitBranch = $null
$gitRemotes = @()
Push-Location $Workspace
try {
  git rev-parse --is-inside-work-tree *> $null
  if ($LASTEXITCODE -eq 0) {
    $gitUncommitted = @(git status --porcelain).Count
    $gitBranch = (git rev-parse --abbrev-ref HEAD 2>$null)
    if ($gitBranch -in @('main','master')) { Add-Check $checks 'branch_protection_hint' 'pass' 'Protect default branch with required reviews and status checks.' }
    else { Add-Check $checks 'branch_protection_hint' 'pass' 'Protect default branch and require PR merges.' }

    if ($RequireCleanWorktree -and $gitUncommitted -gt 0) { Add-Check $checks 'clean_worktree_required' 'fail' "$gitUncommitted uncommitted changes." }
    elseif ($gitUncommitted -gt 0) { Add-Check $checks 'clean_worktree_required' 'warn' "$gitUncommitted uncommitted changes." }
    else { Add-Check $checks 'clean_worktree_required' 'pass' 'Worktree clean.' }

    $remoteLines = git remote -v 2>$null
    foreach ($line in $remoteLines) {
      $m = [regex]::Match($line, '^(\S+)\s+(\S+)\s+\((fetch|push)\)$')
      if ($m.Success) { $gitRemotes += [ordered]@{ name=$m.Groups[1].Value; url=(Redact-RemoteUrl $m.Groups[2].Value); direction=$m.Groups[3].Value } }
    }
    if (@($gitRemotes).Count -gt 0) { Add-Check $checks 'git_remote_health' 'pass' 'Git remotes detected.' } else { Add-Check $checks 'git_remote_health' 'warn' 'No git remotes detected.' }
  }
} finally { Pop-Location }

# 11,12) optional checks
$optProc = @(); $optSvc = @()
$config = $null
if (Test-Path -LiteralPath $configPath) { $config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json -Depth 12 }
if ($EnableOptionalProcessChecks -and $config.process_allowlist) {
  foreach ($e in $config.process_allowlist) {
    $n=[string]$e.name; $min=[int]$e.minimum_count; if ($min -lt 1){$min=1}
    $cnt=@(Get-Process -Name $n -ErrorAction SilentlyContinue).Count
    $ok=($cnt -ge $min)
    $optProc += [ordered]@{ name=$n; minimum_count=$min; observed_count=$cnt; ok=$ok }
  }
  if (@($optProc|Where-Object{-not $_.ok}).Count -eq 0) { Add-Check $checks 'optional_process_checks' 'pass' 'Optional process checks passed.' }
  else { Add-Check $checks 'optional_process_checks' 'warn' 'Optional process checks below minimum count.' }
} else {
  Add-Check $checks 'optional_process_checks' 'unknown' 'Optional process checks disabled.'
}
if ($EnableServiceAllowlistChecks -and $config.service_allowlist) {
  foreach ($e in $config.service_allowlist) {
    $n=[string]$e.name; $exp=[string]$e.expected_status; $svc=Get-Service -Name $n -ErrorAction SilentlyContinue
    $obs=if($svc){[string]$svc.Status}else{'NotInstalled'}; $ok=($obs -eq $exp)
    $optSvc += [ordered]@{ name=$n; expected_status=$exp; observed_status=$obs; ok=$ok }
  }
  if (@($optSvc|Where-Object{-not $_.ok}).Count -eq 0) { Add-Check $checks 'service_allowlist_checks' 'pass' 'Service allowlist checks passed.' }
  else { Add-Check $checks 'service_allowlist_checks' 'warn' 'Service allowlist mismatch.' }
} else {
  Add-Check $checks 'service_allowlist_checks' 'unknown' 'Service allowlist checks disabled.'
}

# 13 placeholder
Add-Check $checks 'hardware_temperature' 'unknown' 'Placeholder only; provider-specific sensor integration required.'

# 18 duplicate large files
$dupThreshold=[int64]$DuplicateMinMB*1MB
$large=Get-ChildItem -LiteralPath $Workspace -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -ge $dupThreshold }
$dupGroups=@()
if (@($large).Count -gt 1) {
  $rows=foreach($f in $large){$h=Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256; [ordered]@{file=$f.FullName;sha256=$h.Hash;length=$f.Length}}
  $dupGroups=@($rows|Group-Object sha256|Where-Object{$_.Count -gt 1}|ForEach-Object{[ordered]@{sha256=$_.Name;count=$_.Count;files=@($_.Group.file)}})
}
if (@($dupGroups).Count -gt 0) { Add-Check $checks 'duplicate_large_files' 'warn' ('Duplicate groups: ' + @($dupGroups).Count) }
else { Add-Check $checks 'duplicate_large_files' 'pass' 'No duplicate large-file groups found.' }

# 20 encoding and 21 signing
$scanFiles=@()
$scanFiles += Get-ChildItem -LiteralPath (Join-Path $Workspace 'tools\healthcheck') -Recurse -File -Include *.ps1,*.json,*.md -ErrorAction SilentlyContinue
$launcher=Join-Path $Workspace 'run_healthcheck.ps1'; if (Test-Path -LiteralPath $launcher){$scanFiles += Get-Item -LiteralPath $launcher}
$scanFiles=@($scanFiles|Sort-Object FullName -Unique)
$encoding=@(); $bomCount=0
foreach($f in $scanFiles){$bom=Test-Utf8Bom $f.FullName; if($bom){$bomCount++}; $encoding+=[ordered]@{file=$f.FullName;utf8_bom=$bom}}
if ($bomCount -eq 0) { Add-Check $checks 'encoding_consistency' 'pass' 'No UTF-8 BOM detected.' } else { Add-Check $checks 'encoding_consistency' 'warn' "$bomCount files contain UTF-8 BOM." }
$sigs=@(); $badSig=0
foreach($f in ($scanFiles|Where-Object{$_.Extension -ieq '.ps1'})){ $s=Get-AuthenticodeSignature -FilePath $f.FullName; $sigs+=[ordered]@{file=$f.FullName;status=[string]$s.Status}; if($s.Status -notin @('Valid','NotSigned')){$badSig++} }
if ($badSig -eq 0) { Add-Check $checks 'script_signing' 'pass' 'Script signatures valid or unsigned.' } else { Add-Check $checks 'script_signing' 'warn' 'Invalid script signature detected.' }

# 19 workspace trend
$allFiles=Get-ChildItem -LiteralPath $Workspace -Recurse -File -ErrorAction SilentlyContinue
$fileCount=@($allFiles).Count
$totalBytes=[int64](($allFiles|Measure-Object Length -Sum).Sum)
$sizeTrendPath=Join-Path $outputRoot 'workspace_size_trend.csv'
[ordered]@{timestamp=(Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK');run_id=$report.run_id;file_count=$fileCount;total_bytes=$totalBytes;total_gb=[math]::Round($totalBytes/1GB,4)} | Export-Csv -LiteralPath $sizeTrendPath -NoTypeInformation -Append -Encoding UTF8

# 23 retention override already handled; rotation list
$rotationCandidates=Get-ChildItem -LiteralPath $outputRoot -Directory -Filter 'healthcheck_*' | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$LogRetentionDays) } | Select-Object FullName,LastWriteTime
$rotationPath=Join-Path $runDir 'rotation_candidates.json'
[ordered]@{mode='report_only_no_delete';retention_days=$LogRetentionDays;candidate_count=@($rotationCandidates).Count;candidates=$rotationCandidates;prune_requires_token='APPROVE_DELETE:healthcheck_log_rotation'} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $rotationPath -Encoding UTF8

# 6 archive without delete
$archiveActions=@(); $archiveDir=Join-Path $outputRoot 'archives'
if ($ArchiveOldRuns -and @($rotationCandidates).Count -gt 0) {
  New-Item -ItemType Directory -Path $archiveDir -Force | Out-Null
  foreach($cand in $rotationCandidates){$name=Split-Path -Leaf $cand.FullName; $zip=Join-Path $archiveDir ($name+'.zip'); if(-not(Test-Path -LiteralPath $zip)){Compress-Archive -Path (Join-Path $cand.FullName '*') -DestinationPath $zip -CompressionLevel Optimal; $archiveActions+=[ordered]@{run=$name;archive=$zip;action='created'}} else {$archiveActions+=[ordered]@{run=$name;archive=$zip;action='exists'}}}
}
$archivePath=Join-Path $runDir 'archive_actions.json'
[ordered]@{enabled=[bool]$ArchiveOldRuns;actions=$archiveActions} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $archivePath -Encoding UTF8

# 4 checks csv and metrics csv
$checksCsv=Join-Path $runDir 'checks.csv'
$metricsCsv=Join-Path $runDir 'metrics.csv'
$checks | Select-Object name,status,message | Export-Csv -LiteralPath $checksCsv -NoTypeInformation -Encoding UTF8

$warn=@($checks|Where-Object{$_.status -eq 'warn'}).Count
$fail=@($checks|Where-Object{$_.status -eq 'fail'}).Count
$pass=@($checks|Where-Object{$_.status -eq 'pass'}).Count
$unknown=@($checks|Where-Object{$_.status -eq 'unknown'}).Count
$exit=0
if($fail -gt 0){$exit=2}elseif($warn -gt 0){$exit=1}
if($Strict -and $warn -gt 0){$exit=2}

[ordered]@{run_id=$report.run_id;generated_at=$report.generated_at;pass=$pass;warn=$warn;fail=$fail;unknown=$unknown;exit_code=$exit;disk_free_gb=$report.disk.primary.free_gb;free_memory_gb=$report.system.cpu_ram.free_memory_gb;workspace_file_count=$fileCount;workspace_total_gb=[math]::Round($totalBytes/1GB,4)} | Export-Csv -LiteralPath $metricsCsv -NoTypeInformation -Encoding UTF8
$globalMetrics=Join-Path $outputRoot 'metrics_trend.csv'
Import-Csv -LiteralPath $metricsCsv | Export-Csv -LiteralPath $globalMetrics -NoTypeInformation -Append -Encoding UTF8

# enrich report
$report = $report | ConvertTo-Json -Depth 16 | ConvertFrom-Json -AsHashtable -Depth 16
$report['checks'] = [object[]]($checks | ForEach-Object { [CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [int]$WarnDiskFreeGB = 100,
  [double]$WarnMemoryAvailableGB = 4.0,
  [int]$LogRetentionDays = 30,
  [switch]$Strict,
  [switch]$RequireCleanWorktree,
  [switch]$EnableOptionalProcessChecks,
  [switch]$EnableServiceAllowlistChecks,
  [switch]$ArchiveOldRuns,
  [switch]$SelfTest,
  [int]$DuplicateMinMB = 100
)

$ErrorActionPreference = 'Stop'
$start = Get-Date
if ($env:VO3LKR_HEALTHCHECK_RETENTION_DAYS -match '^\d+$') { $LogRetentionDays = [int]$env:VO3LKR_HEALTHCHECK_RETENTION_DAYS }

$outputRoot = Join-Path $Workspace 'output\task_logs\healthcheck'
$configPath = Join-Path $PSScriptRoot 'healthcheck.config.json'
$schemaPath = Join-Path $PSScriptRoot 'report.schema.json'
$baseScript = Join-Path $PSScriptRoot 'healthcheck.ps1'

function Parse-KeyVals([string[]]$lines) {
  $map = @{}
  foreach ($l in $lines) {
    if ($l -match '^(\w+)=(.+)$') { $map[$matches[1]] = $matches[2] }
  }
  return $map
}
function Redact-RemoteUrl([string]$url) {
  if ([string]::IsNullOrWhiteSpace($url)) { return $url }
  return ($url -replace '://[^/@\s]+@', '://[REDACTED]@')
}
function Test-Utf8Bom([string]$Path) {
  $b = [System.IO.File]::ReadAllBytes($Path)
  if ($b.Length -lt 3) { return $false }
  return ($b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF)
}
function Add-Check([System.Collections.Generic.List[object]]$list,[string]$name,[string]$status,[string]$message) {
  $list.Add([ordered]@{ name=$name; status=$status; message=$message }) | Out-Null
}

if ($SelfTest) {
  $self = [ordered]@{ generated_at=(Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK'); parser_ok=$false; schema_ok=$false; parser_errors=0; schema_error=$null }
  $t=$null;$e=$null
  [System.Management.Automation.Language.Parser]::ParseFile($baseScript,[ref]$t,[ref]$e) | Out-Null
  $self.parser_errors=@($e).Count
  $self.parser_ok=($self.parser_errors -eq 0)
  if (Test-Path -LiteralPath $schemaPath) {
    $sample=[ordered]@{ schema_version='1.0.0'; generated_at='x'; workspace='x'; run_id='x'; run_dir='x'; checks=@(); disk=@{}; tools=@{}; openssh=@{}; system=@{}; summary=@{pass=0;warn=0;fail=0;exit_code=0}; exit_code_policy=@{pass=0;warning=1;failure=2} }
    try { $self.schema_ok = (($sample|ConvertTo-Json -Depth 5) | Test-Json -SchemaFile $schemaPath) } catch { $self.schema_error=$_.Exception.Message }
  }
  New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
  $selfPath = Join-Path $outputRoot 'selftest_latest.json'
  $self | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $selfPath -Encoding UTF8
  Write-Output "SELFTEST_JSON=$selfPath"
  Write-Output "PARSER_OK=$($self.parser_ok)"
  Write-Output "SCHEMA_OK=$($self.schema_ok)"
  if ($self.parser_ok -and $self.schema_ok) { exit 0 } else { exit 2 }
}

New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
$baseOut = & $baseScript -Workspace $Workspace -WarnDiskFreeGB $WarnDiskFreeGB -WarnMemoryAvailableGB $WarnMemoryAvailableGB -LogRetentionDays $LogRetentionDays 2>&1
$baseExit = $LASTEXITCODE
$kv = Parse-KeyVals -lines @($baseOut | ForEach-Object { $_.ToString() })
if (-not $kv.ContainsKey('RUN_DIR') -or -not $kv.ContainsKey('REPORT_JSON')) { throw 'Base healthcheck did not return expected output keys.' }
$runDir = $kv['RUN_DIR']
$reportPath = $kv['REPORT_JSON']
$report = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json -Depth 16
$checks = New-Object System.Collections.Generic.List[object]
foreach ($c in $report.checks) { $checks.Add([ordered]@{ name=$c.name; status=$c.status; message=$c.message }) | Out-Null }

# 1) ensure .gitignore coverage
$gitignorePath = Join-Path $Workspace '.gitignore'
$requiredIgnore = @('output/','output/task_logs/','output/task_logs/healthcheck/')
if (-not (Test-Path -LiteralPath $gitignorePath)) { Set-Content -LiteralPath $gitignorePath -Value "# Vo3lk3r healthcheck ignores`n" -Encoding UTF8 }
$gi = Get-Content -LiteralPath $gitignorePath
$added = @()
foreach ($pat in $requiredIgnore) { if ($gi -notcontains $pat) { Add-Content -LiteralPath $gitignorePath -Value $pat; $added += $pat } }
if (@($added).Count -gt 0) { Add-Check $checks 'gitignore_output_autofix' 'pass' ('Added ignore patterns: ' + ($added -join ', ')) } else { Add-Check $checks 'gitignore_output_autofix' 'pass' 'Ignore patterns already present.' }

# 2,3) clean worktree + strict mode
$gitUncommitted = $null
$gitBranch = $null
$gitRemotes = @()
Push-Location $Workspace
try {
  git rev-parse --is-inside-work-tree *> $null
  if ($LASTEXITCODE -eq 0) {
    $gitUncommitted = @(git status --porcelain).Count
    $gitBranch = (git rev-parse --abbrev-ref HEAD 2>$null)
    if ($gitBranch -in @('main','master')) { Add-Check $checks 'branch_protection_hint' 'pass' 'Protect default branch with required reviews and status checks.' }
    else { Add-Check $checks 'branch_protection_hint' 'pass' 'Protect default branch and require PR merges.' }

    if ($RequireCleanWorktree -and $gitUncommitted -gt 0) { Add-Check $checks 'clean_worktree_required' 'fail' "$gitUncommitted uncommitted changes." }
    elseif ($gitUncommitted -gt 0) { Add-Check $checks 'clean_worktree_required' 'warn' "$gitUncommitted uncommitted changes." }
    else { Add-Check $checks 'clean_worktree_required' 'pass' 'Worktree clean.' }

    $remoteLines = git remote -v 2>$null
    foreach ($line in $remoteLines) {
      $m = [regex]::Match($line, '^(\S+)\s+(\S+)\s+\((fetch|push)\)$')
      if ($m.Success) { $gitRemotes += [ordered]@{ name=$m.Groups[1].Value; url=(Redact-RemoteUrl $m.Groups[2].Value); direction=$m.Groups[3].Value } }
    }
    if (@($gitRemotes).Count -gt 0) { Add-Check $checks 'git_remote_health' 'pass' 'Git remotes detected.' } else { Add-Check $checks 'git_remote_health' 'warn' 'No git remotes detected.' }
  }
} finally { Pop-Location }

# 11,12) optional checks
$optProc = @(); $optSvc = @()
$config = $null
if (Test-Path -LiteralPath $configPath) { $config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json -Depth 12 }
if ($EnableOptionalProcessChecks -and $config.process_allowlist) {
  foreach ($e in $config.process_allowlist) {
    $n=[string]$e.name; $min=[int]$e.minimum_count; if ($min -lt 1){$min=1}
    $cnt=@(Get-Process -Name $n -ErrorAction SilentlyContinue).Count
    $ok=($cnt -ge $min)
    $optProc += [ordered]@{ name=$n; minimum_count=$min; observed_count=$cnt; ok=$ok }
  }
  if (@($optProc|Where-Object{-not $_.ok}).Count -eq 0) { Add-Check $checks 'optional_process_checks' 'pass' 'Optional process checks passed.' }
  else { Add-Check $checks 'optional_process_checks' 'warn' 'Optional process checks below minimum count.' }
} else {
  Add-Check $checks 'optional_process_checks' 'unknown' 'Optional process checks disabled.'
}
if ($EnableServiceAllowlistChecks -and $config.service_allowlist) {
  foreach ($e in $config.service_allowlist) {
    $n=[string]$e.name; $exp=[string]$e.expected_status; $svc=Get-Service -Name $n -ErrorAction SilentlyContinue
    $obs=if($svc){[string]$svc.Status}else{'NotInstalled'}; $ok=($obs -eq $exp)
    $optSvc += [ordered]@{ name=$n; expected_status=$exp; observed_status=$obs; ok=$ok }
  }
  if (@($optSvc|Where-Object{-not $_.ok}).Count -eq 0) { Add-Check $checks 'service_allowlist_checks' 'pass' 'Service allowlist checks passed.' }
  else { Add-Check $checks 'service_allowlist_checks' 'warn' 'Service allowlist mismatch.' }
} else {
  Add-Check $checks 'service_allowlist_checks' 'unknown' 'Service allowlist checks disabled.'
}

# 13 placeholder
Add-Check $checks 'hardware_temperature' 'unknown' 'Placeholder only; provider-specific sensor integration required.'

# 18 duplicate large files
$dupThreshold=[int64]$DuplicateMinMB*1MB
$large=Get-ChildItem -LiteralPath $Workspace -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -ge $dupThreshold }
$dupGroups=@()
if (@($large).Count -gt 1) {
  $rows=foreach($f in $large){$h=Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256; [ordered]@{file=$f.FullName;sha256=$h.Hash;length=$f.Length}}
  $dupGroups=@($rows|Group-Object sha256|Where-Object{$_.Count -gt 1}|ForEach-Object{[ordered]@{sha256=$_.Name;count=$_.Count;files=@($_.Group.file)}})
}
if (@($dupGroups).Count -gt 0) { Add-Check $checks 'duplicate_large_files' 'warn' ('Duplicate groups: ' + @($dupGroups).Count) }
else { Add-Check $checks 'duplicate_large_files' 'pass' 'No duplicate large-file groups found.' }

# 20 encoding and 21 signing
$scanFiles=@()
$scanFiles += Get-ChildItem -LiteralPath (Join-Path $Workspace 'tools\healthcheck') -Recurse -File -Include *.ps1,*.json,*.md -ErrorAction SilentlyContinue
$launcher=Join-Path $Workspace 'run_healthcheck.ps1'; if (Test-Path -LiteralPath $launcher){$scanFiles += Get-Item -LiteralPath $launcher}
$scanFiles=@($scanFiles|Sort-Object FullName -Unique)
$encoding=@(); $bomCount=0
foreach($f in $scanFiles){$bom=Test-Utf8Bom $f.FullName; if($bom){$bomCount++}; $encoding+=[ordered]@{file=$f.FullName;utf8_bom=$bom}}
if ($bomCount -eq 0) { Add-Check $checks 'encoding_consistency' 'pass' 'No UTF-8 BOM detected.' } else { Add-Check $checks 'encoding_consistency' 'warn' "$bomCount files contain UTF-8 BOM." }
$sigs=@(); $badSig=0
foreach($f in ($scanFiles|Where-Object{$_.Extension -ieq '.ps1'})){ $s=Get-AuthenticodeSignature -FilePath $f.FullName; $sigs+=[ordered]@{file=$f.FullName;status=[string]$s.Status}; if($s.Status -notin @('Valid','NotSigned')){$badSig++} }
if ($badSig -eq 0) { Add-Check $checks 'script_signing' 'pass' 'Script signatures valid or unsigned.' } else { Add-Check $checks 'script_signing' 'warn' 'Invalid script signature detected.' }

# 19 workspace trend
$allFiles=Get-ChildItem -LiteralPath $Workspace -Recurse -File -ErrorAction SilentlyContinue
$fileCount=@($allFiles).Count
$totalBytes=[int64](($allFiles|Measure-Object Length -Sum).Sum)
$sizeTrendPath=Join-Path $outputRoot 'workspace_size_trend.csv'
[ordered]@{timestamp=(Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK');run_id=$report.run_id;file_count=$fileCount;total_bytes=$totalBytes;total_gb=[math]::Round($totalBytes/1GB,4)} | Export-Csv -LiteralPath $sizeTrendPath -NoTypeInformation -Append -Encoding UTF8

# 23 retention override already handled; rotation list
$rotationCandidates=Get-ChildItem -LiteralPath $outputRoot -Directory -Filter 'healthcheck_*' | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$LogRetentionDays) } | Select-Object FullName,LastWriteTime
$rotationPath=Join-Path $runDir 'rotation_candidates.json'
[ordered]@{mode='report_only_no_delete';retention_days=$LogRetentionDays;candidate_count=@($rotationCandidates).Count;candidates=$rotationCandidates;prune_requires_token='APPROVE_DELETE:healthcheck_log_rotation'} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $rotationPath -Encoding UTF8

# 6 archive without delete
$archiveActions=@(); $archiveDir=Join-Path $outputRoot 'archives'
if ($ArchiveOldRuns -and @($rotationCandidates).Count -gt 0) {
  New-Item -ItemType Directory -Path $archiveDir -Force | Out-Null
  foreach($cand in $rotationCandidates){$name=Split-Path -Leaf $cand.FullName; $zip=Join-Path $archiveDir ($name+'.zip'); if(-not(Test-Path -LiteralPath $zip)){Compress-Archive -Path (Join-Path $cand.FullName '*') -DestinationPath $zip -CompressionLevel Optimal; $archiveActions+=[ordered]@{run=$name;archive=$zip;action='created'}} else {$archiveActions+=[ordered]@{run=$name;archive=$zip;action='exists'}}}
}
$archivePath=Join-Path $runDir 'archive_actions.json'
[ordered]@{enabled=[bool]$ArchiveOldRuns;actions=$archiveActions} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $archivePath -Encoding UTF8

# 4 checks csv and metrics csv
$checksCsv=Join-Path $runDir 'checks.csv'
$metricsCsv=Join-Path $runDir 'metrics.csv'
$checks | Select-Object name,status,message | Export-Csv -LiteralPath $checksCsv -NoTypeInformation -Encoding UTF8

$warn=@($checks|Where-Object{$_.status -eq 'warn'}).Count
$fail=@($checks|Where-Object{$_.status -eq 'fail'}).Count
$pass=@($checks|Where-Object{$_.status -eq 'pass'}).Count
$unknown=@($checks|Where-Object{$_.status -eq 'unknown'}).Count
$exit=0
if($fail -gt 0){$exit=2}elseif($warn -gt 0){$exit=1}
if($Strict -and $warn -gt 0){$exit=2}

[ordered]@{run_id=$report.run_id;generated_at=$report.generated_at;pass=$pass;warn=$warn;fail=$fail;unknown=$unknown;exit_code=$exit;disk_free_gb=$report.disk.primary.free_gb;free_memory_gb=$report.system.cpu_ram.free_memory_gb;workspace_file_count=$fileCount;workspace_total_gb=[math]::Round($totalBytes/1GB,4)} | Export-Csv -LiteralPath $metricsCsv -NoTypeInformation -Encoding UTF8
$globalMetrics=Join-Path $outputRoot 'metrics_trend.csv'
Import-Csv -LiteralPath $metricsCsv | Export-Csv -LiteralPath $globalMetrics -NoTypeInformation -Append -Encoding UTF8

# enrich report
$report = $report | ConvertTo-Json -Depth 16 | ConvertFrom-Json -AsHashtable -Depth 16
$report['checks'] = @($checks)
$report['optional'] = [ordered]@{ process_checks_enabled=[bool]$EnableOptionalProcessChecks; process_checks=$optProc; service_checks_enabled=[bool]$EnableServiceAllowlistChecks; service_checks=$optSvc }
if (-not $report.ContainsKey('tools')) { $report['tools'] = [ordered]@{} }
if (-not $report['tools'].ContainsKey('git')) { $report['tools']['git'] = [ordered]@{} }
$report['tools']['git']['remote_health'] = [ordered]@{ remote_count=@($gitRemotes|Select-Object name -Unique).Count; remotes=$gitRemotes }
$report['tools']['git']['branch'] = $gitBranch
$report['tools']['git']['branch_protection_hint'] = if($gitBranch -in @('main','master')){'Protect default branch with required reviews and status checks.'}else{'Protect default branch and require PR merges.'}
$report['diagnostics'] = [ordered]@{ encoding_scan=$encoding; script_signatures=$sigs; duplicate_large_file_groups=$dupGroups }
if (-not $report.ContainsKey('warning_thresholds')) { $report['warning_thresholds'] = [ordered]@{} }
$report['warning_thresholds']['log_retention_days'] = $LogRetentionDays
$report['summary'] = [ordered]@{ pass=$pass; warn=$warn; fail=$fail; unknown=$unknown; exit_code=$exit; strict_mode=[bool]$Strict; clean_worktree_required=[bool]$RequireCleanWorktree }
$report['runtime_ms'] = [int]((Get-Date)-$start).TotalMilliseconds

# schema validate
$schemaValidation=[ordered]@{available=$false;passed=$false;error=$null}
if(Test-Path -LiteralPath $schemaPath){$schemaValidation.available=$true; try{$schemaValidation.passed=((($report|ConvertTo-Json -Depth 16)|Test-Json -SchemaFile $schemaPath))}catch{$schemaValidation.error=$_.Exception.Message}}
$report.schema_validation=$schemaValidation

# write report variants
$jsonPath=Join-Path $runDir 'report.json'
$txtPath=Join-Path $runDir 'report.txt'
$mdPath=Join-Path $runDir 'report.md'
$report | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath $jsonPath -Encoding UTF8
@(
  'Workspace Health Check Plus',
  "Generated: $($report.generated_at)",
  "Run ID: $($report.run_id)",
  "Summary: pass=$pass warn=$warn fail=$fail unknown=$unknown exit_code=$exit",
  "StrictMode=$Strict CleanWorktreeRequired=$RequireCleanWorktree",
  "DiskFreeGB=$($report.disk.primary.free_gb)",
  "FreeMemoryGB=$($report.system.cpu_ram.free_memory_gb)",
  "GitBranch=$gitBranch",
  "OpenSSH=$($report.openssh.status)",
  '',
  'Warnings/Failures:'
) + @($checks|Where-Object{$_.status -in @('warn','fail')}|ForEach-Object{"- $($_.name): $($_.status) ($($_.message))"}) | Set-Content -LiteralPath $txtPath -Encoding UTF8
@(
  '# Workspace Health Check Plus',
  "- Run ID: $($report.run_id)",
  "- Summary: pass=$pass warn=$warn fail=$fail unknown=$unknown exit_code=$exit",
  '',
  '## Checks'
) + @($checks|ForEach-Object{"- **$($_.name)**: $($_.status) - $($_.message)"}) | Set-Content -LiteralPath $mdPath -Encoding UTF8

# 14 index and 15 operator summary
$indexPath=Join-Path $outputRoot 'latest.json'
[ordered]@{latest_run=$report.run_id;report_json=$jsonPath;generated_at=$report.generated_at;exit_code=$exit} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $indexPath -Encoding UTF8
$opPath=Join-Path $runDir 'operator_summary.txt'
@("RUN_ID=$($report.run_id)","EXIT_CODE=$exit","PASS=$pass","WARN=$warn","FAIL=$fail","UNKNOWN=$unknown","DISK_FREE_GB=$($report.disk.primary.free_gb)","FREE_MEMORY_GB=$($report.system.cpu_ram.free_memory_gb)","GIT_BRANCH=$gitBranch","OPENSSH_STATUS=$($report.openssh.status)") | Set-Content -LiteralPath $opPath -Encoding UTF8

# 22 optional scheduled task registration helper output note
$scheduleNote=Join-Path $runDir 'schedule_note.txt'
'Scheduled task registration is available via tools/healthcheck/register_scheduled_task.ps1 and disabled by default.' | Set-Content -LiteralPath $scheduleNote -Encoding UTF8

# 24 self-test pointer
$selfHint=Join-Path $runDir 'selftest_hint.txt'
'Run: pwsh -File tools/healthcheck/healthcheck_plus.ps1 -SelfTest' | Set-Content -LiteralPath $selfHint -Encoding UTF8

# 16/17 timing
$timingPath=Join-Path $runDir 'timings.json'
[ordered]@{ runtime_ms=$report.runtime_ms; base_exit_code=$baseExit } | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $timingPath -Encoding UTF8

# checksums and exit code file
$sumPath=Join-Path $runDir 'checksums.json'
$hashes=@(); foreach($f in @($jsonPath,$txtPath,$mdPath,$checksCsv,$metricsCsv,$rotationPath,$archivePath,$indexPath,$opPath,$timingPath)){if(Test-Path -LiteralPath $f){$h=Get-FileHash -LiteralPath $f -Algorithm SHA256; $hashes+=[ordered]@{file=$f;sha256=$h.Hash}}}
$hashes | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $sumPath -Encoding UTF8
$exitPath=Join-Path $runDir 'exit_code.txt'
@("ExitCode=$exit",'Policy: pass=0 warning=1 failure=2',"StrictMode=$Strict","RequireCleanWorktree=$RequireCleanWorktree") | Set-Content -LiteralPath $exitPath -Encoding UTF8

Write-Output "RUN_DIR=$runDir"
Write-Output "REPORT_JSON=$jsonPath"
Write-Output "REPORT_TXT=$txtPath"
Write-Output "REPORT_MD=$mdPath"
Write-Output "CHECKS_CSV=$checksCsv"
Write-Output "METRICS_CSV=$metricsCsv"
Write-Output "INDEX_JSON=$indexPath"
Write-Output "CHECKSUMS_JSON=$sumPath"
Write-Output "SUMMARY_PASS=$pass"
Write-Output "SUMMARY_WARN=$warn"
Write-Output "SUMMARY_FAIL=$fail"
Write-Output "SUMMARY_UNKNOWN=$unknown"
Write-Output "EXIT_CODE=$exit"
exit $exit




 })
$report['optional'] = [ordered]@{ process_checks_enabled=[bool]$EnableOptionalProcessChecks; process_checks=$optProc; service_checks_enabled=[bool]$EnableServiceAllowlistChecks; service_checks=$optSvc }
if (-not $report.ContainsKey('tools')) { $report['tools'] = [ordered]@{} }
if (-not $report['tools'].ContainsKey('git')) { $report['tools']['git'] = [ordered]@{} }
$report['tools']['git']['remote_health'] = [ordered]@{ remote_count=@($gitRemotes|Select-Object name -Unique).Count; remotes=$gitRemotes }
$report['tools']['git']['branch'] = $gitBranch
$report['tools']['git']['branch_protection_hint'] = if($gitBranch -in @('main','master')){'Protect default branch with required reviews and status checks.'}else{'Protect default branch and require PR merges.'}
$report['diagnostics'] = [ordered]@{ encoding_scan=$encoding; script_signatures=$sigs; duplicate_large_file_groups=$dupGroups }
if (-not $report.ContainsKey('warning_thresholds')) { $report['warning_thresholds'] = [ordered]@{} }
$report['warning_thresholds']['log_retention_days'] = $LogRetentionDays
$report['summary'] = [ordered]@{ pass=$pass; warn=$warn; fail=$fail; unknown=$unknown; exit_code=$exit; strict_mode=[bool]$Strict; clean_worktree_required=[bool]$RequireCleanWorktree }
$report['runtime_ms'] = [int]((Get-Date)-$start).TotalMilliseconds

# schema validate
$schemaValidation=[ordered]@{available=$false;passed=$false;error=$null}
if(Test-Path -LiteralPath $schemaPath){$schemaValidation.available=$true; try{$schemaValidation.passed=((($report|ConvertTo-Json -Depth 16)|Test-Json -SchemaFile $schemaPath))}catch{$schemaValidation.error=$_.Exception.Message}}
$report.schema_validation=$schemaValidation

# write report variants
$jsonPath=Join-Path $runDir 'report.json'
$txtPath=Join-Path $runDir 'report.txt'
$mdPath=Join-Path $runDir 'report.md'
$report | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath $jsonPath -Encoding UTF8
@(
  'Workspace Health Check Plus',
  "Generated: $($report.generated_at)",
  "Run ID: $($report.run_id)",
  "Summary: pass=$pass warn=$warn fail=$fail unknown=$unknown exit_code=$exit",
  "StrictMode=$Strict CleanWorktreeRequired=$RequireCleanWorktree",
  "DiskFreeGB=$($report.disk.primary.free_gb)",
  "FreeMemoryGB=$($report.system.cpu_ram.free_memory_gb)",
  "GitBranch=$gitBranch",
  "OpenSSH=$($report.openssh.status)",
  '',
  'Warnings/Failures:'
) + @($checks|Where-Object{$_.status -in @('warn','fail')}|ForEach-Object{"- $($_.name): $($_.status) ($($_.message))"}) | Set-Content -LiteralPath $txtPath -Encoding UTF8
@(
  '# Workspace Health Check Plus',
  "- Run ID: $($report.run_id)",
  "- Summary: pass=$pass warn=$warn fail=$fail unknown=$unknown exit_code=$exit",
  '',
  '## Checks'
) + @($checks|ForEach-Object{"- **$($_.name)**: $($_.status) - $($_.message)"}) | Set-Content -LiteralPath $mdPath -Encoding UTF8

# 14 index and 15 operator summary
$indexPath=Join-Path $outputRoot 'latest.json'
[ordered]@{latest_run=$report.run_id;report_json=$jsonPath;generated_at=$report.generated_at;exit_code=$exit} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $indexPath -Encoding UTF8
$opPath=Join-Path $runDir 'operator_summary.txt'
@("RUN_ID=$($report.run_id)","EXIT_CODE=$exit","PASS=$pass","WARN=$warn","FAIL=$fail","UNKNOWN=$unknown","DISK_FREE_GB=$($report.disk.primary.free_gb)","FREE_MEMORY_GB=$($report.system.cpu_ram.free_memory_gb)","GIT_BRANCH=$gitBranch","OPENSSH_STATUS=$($report.openssh.status)") | Set-Content -LiteralPath $opPath -Encoding UTF8

# 22 optional scheduled task registration helper output note
$scheduleNote=Join-Path $runDir 'schedule_note.txt'
'Scheduled task registration is available via tools/healthcheck/register_scheduled_task.ps1 and disabled by default.' | Set-Content -LiteralPath $scheduleNote -Encoding UTF8

# 24 self-test pointer
$selfHint=Join-Path $runDir 'selftest_hint.txt'
'Run: pwsh -File tools/healthcheck/healthcheck_plus.ps1 -SelfTest' | Set-Content -LiteralPath $selfHint -Encoding UTF8

# 16/17 timing
$timingPath=Join-Path $runDir 'timings.json'
[ordered]@{ runtime_ms=$report.runtime_ms; base_exit_code=$baseExit } | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $timingPath -Encoding UTF8

# checksums and exit code file
$sumPath=Join-Path $runDir 'checksums.json'
$hashes=@(); foreach($f in @($jsonPath,$txtPath,$mdPath,$checksCsv,$metricsCsv,$rotationPath,$archivePath,$indexPath,$opPath,$timingPath)){if(Test-Path -LiteralPath $f){$h=Get-FileHash -LiteralPath $f -Algorithm SHA256; $hashes+=[ordered]@{file=$f;sha256=$h.Hash}}}
$hashes | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $sumPath -Encoding UTF8
$exitPath=Join-Path $runDir 'exit_code.txt'
@("ExitCode=$exit",'Policy: pass=0 warning=1 failure=2',"StrictMode=$Strict","RequireCleanWorktree=$RequireCleanWorktree") | Set-Content -LiteralPath $exitPath -Encoding UTF8

Write-Output "RUN_DIR=$runDir"
Write-Output "REPORT_JSON=$jsonPath"
Write-Output "REPORT_TXT=$txtPath"
Write-Output "REPORT_MD=$mdPath"
Write-Output "CHECKS_CSV=$checksCsv"
Write-Output "METRICS_CSV=$metricsCsv"
Write-Output "INDEX_JSON=$indexPath"
Write-Output "CHECKSUMS_JSON=$sumPath"
Write-Output "SUMMARY_PASS=$pass"
Write-Output "SUMMARY_WARN=$warn"
Write-Output "SUMMARY_FAIL=$fail"
Write-Output "SUMMARY_UNKNOWN=$unknown"
Write-Output "EXIT_CODE=$exit"
exit $exit





