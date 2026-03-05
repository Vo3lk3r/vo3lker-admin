[CmdletBinding()]
param(
  [string]$Workspace = "C:\Users\volke\Vo3lk3r",
  [switch]$CiSafe,
  [int]$Retries = 2
)

$ErrorActionPreference = "Stop"

function UtcNow { (Get-Date).ToUniversalTime().ToString("o") }
function Add-RunLog([string]$LogPath,[string]$Line){ Add-Content -LiteralPath $LogPath -Value ("[{0}] {1}" -f (UtcNow),$Line) }
function Test-Utf8Bom([string]$Path){ $b=[System.IO.File]::ReadAllBytes($Path); if($b.Length -lt 3){return $false}; return ($b[0]-eq 0xEF -and $b[1]-eq 0xBB -and $b[2]-eq 0xBF) }

function Resolve-InventoryBase([string]$Root){
  $primary = Join-Path $Root '04_OUTPUT\output'
  if(Test-Path -LiteralPath $primary -PathType Container){ return $primary }
  return (Join-Path $Root 'output')
}

function Invoke-WithRetry {
  param([string]$Name,[scriptblock]$Block,[int]$Attempts=2,[string]$LogPath)
  $start=Get-Date
  $lastErr=$null
  for($i=1;$i -le $Attempts;$i++){
    try {
      $res=& $Block
      $dur=[math]::Round(((Get-Date)-$start).TotalMilliseconds,0)
      Add-RunLog $LogPath ("{0} success attempt={1} duration_ms={2}" -f $Name,$i,$dur)
      return [ordered]@{name=$Name;status='ok';attempts=$i;duration_ms=$dur;error=$null;result=$res}
    } catch {
      $lastErr=$_.Exception.Message
      Add-RunLog $LogPath ("{0} fail attempt={1} error={2}" -f $Name,$i,$lastErr)
    }
  }
  $dur=[math]::Round(((Get-Date)-$start).TotalMilliseconds,0)
  return [ordered]@{name=$Name;status='failed';attempts=$Attempts;duration_ms=$dur;error=$lastErr;result=$null}
}

function Read-JsonSafe([string]$Path){
  if(-not (Test-Path -LiteralPath $Path -PathType Leaf)){ return $null }
  return (Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -Depth 20)
}

function New-SectionStatus {
  param(
    [string]$Section,
    [hashtable]$Agent,
    [bool]$SchemaValid,
    [string]$SchemaError,
    [string]$ReportPath,
    [string]$SchemaPath,
    [string]$WarnReason
  )

  $status='ok'
  $reason='healthy'

  if($Agent.status -ne 'ok'){
    $status='fail'
    $reason="collector_failed: $($Agent.error)"
  } elseif(-not $SchemaValid){
    $status='fail'
    if([string]::IsNullOrWhiteSpace($SchemaError)){
      $reason='schema_validation_failed'
    } else {
      $reason="schema_validation_failed: $SchemaError"
    }
  } elseif(-not [string]::IsNullOrWhiteSpace($WarnReason)){
    $status='warn'
    $reason=$WarnReason
  }

  return [ordered]@{
    section = $Section
    status = $status
    reason = $reason
    report = $ReportPath
    schema = $SchemaPath
    schema_valid = [bool]$SchemaValid
  }
}

if(-not (Test-Path -LiteralPath $Workspace -PathType Container)){ throw "Workspace missing: $Workspace" }

$outputBase = Resolve-InventoryBase -Root $Workspace
$inventoryRoot = Join-Path $outputBase 'inventory'
$runsRoot = Join-Path $inventoryRoot 'runs'
$currentRoot = Join-Path $inventoryRoot 'current'

$stamp=(Get-Date).ToUniversalTime().ToString('yyyyMMdd_HHmmss')
$runDir=Join-Path $runsRoot ("run_"+$stamp)
$partsDir=Join-Path $runDir 'parts'
$logDir=Join-Path $runDir 'logging'

foreach($d in @($inventoryRoot,$runsRoot,$currentRoot,$runDir,$partsDir,$logDir)){ New-Item -ItemType Directory -Path $d -Force | Out-Null }

$runLog=Join-Path $runDir 'inventory_execution.log'
"UTC_START=$(UtcNow)" | Set-Content -LiteralPath $runLog -Encoding UTF8

$paths = [ordered]@{
  system_health = Join-Path $partsDir 'system_health_report.json'
  structure = Join-Path $partsDir 'structure_report.json'
  security = Join-Path $partsDir 'security_report.json'
  inventory = Join-Path $partsDir 'inventory_report.json'
}

$portsPolicy=Get-Content -LiteralPath (Join-Path $Workspace 'config\ports.json') -Raw | ConvertFrom-Json -Depth 5
$servicesPolicy=Get-Content -LiteralPath (Join-Path $Workspace 'config\services.json') -Raw | ConvertFrom-Json -Depth 5
$processPolicy=Get-Content -LiteralPath (Join-Path $Workspace 'config\process_policy.json') -Raw | ConvertFrom-Json -Depth 5

$metrics=@()
$warns=New-Object System.Collections.Generic.List[object]

$a1=Invoke-WithRetry -Name 'SYSTEM_HEALTH' -Attempts $Retries -LogPath $runLog -Block {
  $services=@()
  foreach($svcDef in $servicesPolicy.services){
    $s=Get-Service -Name $svcDef.name -ErrorAction SilentlyContinue
    $status=if($s){[string]$s.Status}else{'NotInstalled'}
    $ok=if($svcDef.required){$status -eq $svcDef.expected_status}else{$true}
    $services += [ordered]@{name=$svcDef.name;required=[bool]$svcDef.required;expected_status=$svcDef.expected_status;status=$status;ok=$ok}
  }
  $targetPorts=@($portsPolicy.expected_ports)
  $listeners=Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue
  $portRows=@()
  foreach($port in $targetPorts){
    $m=@($listeners|Where-Object{$_.LocalPort -eq $port})
    $portRows += [ordered]@{port=[int]$port;listening=($m.Count -gt 0);listener_count=$m.Count}
  }
  $caps=Get-WindowsCapability -Online -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'OpenSSH*' } | Select-Object Name,State
  [ordered]@{generated_at_utc=(UtcNow);services=$services;ports=$portRows;windows_capabilities=$caps}
}
$metrics += [ordered]@{agent=$a1.name;status=$a1.status;duration_ms=$a1.duration_ms}
if($a1.status -eq 'ok'){
  $a1.result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $paths.system_health -Encoding UTF8
  foreach($svc in $a1.result.services){ if(-not $svc.ok){ $warns.Add([ordered]@{level='warn';source='SYSTEM_HEALTH';message=("service {0} status={1}" -f $svc.name,$svc.status)}) } }
  foreach($p in $a1.result.ports){ if(-not $p.listening){ $warns.Add([ordered]@{level='warn';source='SYSTEM_HEALTH';message=("expected port not listening: {0}" -f $p.port)}) } }
}

$a2=Invoke-WithRetry -Name 'STRUCTURE_AUDIT' -Attempts $Retries -LogPath $runLog -Block {
  $core=@('tools','agents','docs','output','config')
  $coreRows=@(); foreach($d in $core){ $coreRows += [ordered]@{path=$d;exists=(Test-Path -LiteralPath (Join-Path $Workspace $d) -PathType Container)} }
  $missing=@($coreRows | Where-Object { -not $_.exists } | Select-Object -ExpandProperty path)
  $all=Get-ChildItem -LiteralPath $Workspace -Recurse -Force -ErrorAction SilentlyContinue
  $tree=@(); foreach($i in $all){
    $rel=$i.FullName.Substring($Workspace.Length).TrimStart('\')
    if([string]::IsNullOrWhiteSpace($rel)){continue}
    $depth=($rel -split '[\\/]').Count
    if($depth -le 3){ $tree += [ordered]@{relative_path=$rel;depth=$depth;type=if($i.PSIsContainer){'Directory'}else{'File'}} }
  }
  [ordered]@{generated_at_utc=(UtcNow);depth_limit=3;core_directories=$coreRows;missing_core_directories=$missing;tree=$tree}
}
$metrics += [ordered]@{agent=$a2.name;status=$a2.status;duration_ms=$a2.duration_ms}
if($a2.status -eq 'ok'){
  $a2.result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $paths.structure -Encoding UTF8
  foreach($m in $a2.result.missing_core_directories){ $warns.Add([ordered]@{level='warn';source='STRUCTURE_AUDIT';message=("missing core dir: {0}" -f $m)}) }
}

$a3=Invoke-WithRetry -Name 'SECURITY_BASELINE' -Attempts $Retries -LogPath $runLog -Block {
  $sshPath=Join-Path $env:USERPROFILE '.ssh'
  $sshObj=[ordered]@{exists=(Test-Path -LiteralPath $sshPath);path=$sshPath;owner=$null;access_count=0;access=@()}
  if($sshObj.exists){
    $acl=Get-Acl -LiteralPath $sshPath
    $sshObj.owner=$acl.Owner
    $sshObj.access_count=@($acl.Access).Count
    $sshObj.access=@($acl.Access | ForEach-Object { [ordered]@{identity=$_.IdentityReference.Value;rights=[string]$_.FileSystemRights;type=[string]$_.AccessControlType;inherited=$_.IsInherited} })
  }
  $patterns=@('id_rsa','id_ed25519','id_ecdsa','*.pem','*.p12','*.key')
  $keys=Get-ChildItem -LiteralPath $Workspace -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $n=$_.Name.ToLowerInvariant(); $hit=$false; foreach($p in $patterns){ if($n -like $p){$hit=$true;break} }; $hit }
  $keysOutside=@($keys | Where-Object { $_.FullName -notlike (Join-Path $sshPath '*') } | Select-Object FullName,Length,LastWriteTime)
  $envFiles=Get-ChildItem -LiteralPath $Workspace -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^\.env(\..+)?$' } | Select-Object FullName,Length,LastWriteTime
  [ordered]@{generated_at_utc=(UtcNow);ssh=$sshObj;private_key_candidates_outside_ssh=$keysOutside;private_key_candidate_count=@($keysOutside).Count;env_files=$envFiles;env_file_count=@($envFiles).Count;note='metadata only'}
}
$metrics += [ordered]@{agent=$a3.name;status=$a3.status;duration_ms=$a3.duration_ms}
if($a3.status -eq 'ok'){
  $a3.result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $paths.security -Encoding UTF8
  if($a3.result.private_key_candidate_count -gt 0){ $warns.Add([ordered]@{level='warn';source='SECURITY_BASELINE';message=("private key candidates outside .ssh: {0}" -f $a3.result.private_key_candidate_count)}) }
  if($a3.result.env_file_count -gt 0){ $warns.Add([ordered]@{level='warn';source='SECURITY_BASELINE';message=("env files detected: {0}" -f $a3.result.env_file_count)}) }
}

$a4=Invoke-WithRetry -Name 'INVENTORY' -Attempts $Retries -LogPath $runLog -Block {
  $apps=@(); $source='none'; $err=$null
  $wingetCmd=Get-Command winget -ErrorAction SilentlyContinue
  if($wingetCmd){
    try {
      $raw = cmd /c winget list --accept-source-agreements 2>$null
      if($raw){
        $apps=@($raw | Where-Object { $_ -and $_.Trim().Length -gt 0 })
        $source='winget'
      }
    } catch {
      $err=$_.Exception.Message
    }
  }
  if(@($apps).Count -eq 0){
    $source='registry_fallback'
    $regPaths=@('HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*','HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*')
    $regApps=@(); foreach($rp in $regPaths){ $regApps += Get-ItemProperty -Path $rp -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName } | Select-Object DisplayName,DisplayVersion,Publisher }
    $apps=@($regApps | Sort-Object DisplayName -Unique)
  }
  $procs=Get-Process | Select-Object ProcessName,Id,CPU,WorkingSet,StartTime -ErrorAction SilentlyContinue
  if($CiSafe){ $limit=[int]$processPolicy.ci_safe_process_limit; if($limit -lt 1){$limit=25}; $procs=@($procs | Select-Object -First $limit) }
  [ordered]@{generated_at_utc=(UtcNow);inventory_source=$source;winget_error=$err;installed_apps_count=@($apps).Count;installed_apps=$apps;running_processes=[ordered]@{count=@($procs).Count;items=$procs};ci_safe=[bool]$CiSafe}
}
$metrics += [ordered]@{agent=$a4.name;status=$a4.status;duration_ms=$a4.duration_ms}
if($a4.status -eq 'ok'){
  $a4.result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $paths.inventory -Encoding UTF8
}

$schemas=Join-Path $Workspace 'tools\bootstrap\schemas'
$schemaMap=@(
  @{name='system_health'; report=$paths.system_health; schema=(Join-Path $schemas 'system_health.schema.json')},
  @{name='structure'; report=$paths.structure; schema=(Join-Path $schemas 'structure.schema.json')},
  @{name='security'; report=$paths.security; schema=(Join-Path $schemas 'security.schema.json')},
  @{name='inventory'; report=$paths.inventory; schema=(Join-Path $schemas 'inventory.schema.json')}
)

$valid=@()
foreach($m in $schemaMap){
  $ok=$false; $err=$null
  if((Test-Path -LiteralPath $m.report) -and (Test-Path -LiteralPath $m.schema)){
    try { $ok=(Get-Content -LiteralPath $m.report -Raw | Test-Json -SchemaFile $m.schema) } catch { $err=$_.Exception.Message }
  } else {
    $err='missing report or schema file'
  }
  $valid += [ordered]@{report=$m.name;valid=$ok;error=$err;report_path=$m.report;schema_path=$m.schema}
}

$sys=Read-JsonSafe -Path $paths.system_health
$str=Read-JsonSafe -Path $paths.structure
$sec=Read-JsonSafe -Path $paths.security
$inv=Read-JsonSafe -Path $paths.inventory

$schemaByName=@{}
foreach($v in $valid){ $schemaByName[$v.report]=$v }

$sysWarn=$null
if($a1.status -eq 'ok' -and $sys){
  if(@($sys.services | Where-Object { -not $_.ok }).Count -gt 0){ $sysWarn='one_or_more_required_services_not_ok' }
  if(@($sys.ports | Where-Object { -not $_.listening }).Count -gt 0){ $sysWarn='one_or_more_expected_ports_not_listening' }
}

$strWarn=$null
if($a2.status -eq 'ok' -and $str -and @($str.missing_core_directories).Count -gt 0){ $strWarn='missing_core_directories_detected' }

$secWarn=$null
if($a3.status -eq 'ok' -and $sec){
  if([int]$sec.private_key_candidate_count -gt 0){ $secWarn='private_key_candidates_detected' }
  elseif([int]$sec.env_file_count -gt 0){ $secWarn='env_files_detected' }
}

$invWarn=$null
if($a4.status -eq 'ok' -and $inv){
  if([int]$inv.installed_apps_count -lt 1){ $invWarn='installed_apps_count_zero' }
  elseif([int]$inv.running_processes.count -lt 1){ $invWarn='running_processes_count_zero' }
  elseif([string]::IsNullOrWhiteSpace([string]$inv.inventory_source) -or $inv.inventory_source -eq 'none'){ $invWarn='inventory_source_unresolved' }
}

$sectionStatus=@(
  (New-SectionStatus -Section 'system_health' -Agent $a1 -SchemaValid ([bool]$schemaByName['system_health'].valid) -SchemaError ([string]$schemaByName['system_health'].error) -ReportPath $paths.system_health -SchemaPath $schemaByName['system_health'].schema_path -WarnReason $sysWarn),
  (New-SectionStatus -Section 'structure' -Agent $a2 -SchemaValid ([bool]$schemaByName['structure'].valid) -SchemaError ([string]$schemaByName['structure'].error) -ReportPath $paths.structure -SchemaPath $schemaByName['structure'].schema_path -WarnReason $strWarn),
  (New-SectionStatus -Section 'security' -Agent $a3 -SchemaValid ([bool]$schemaByName['security'].valid) -SchemaError ([string]$schemaByName['security'].error) -ReportPath $paths.security -SchemaPath $schemaByName['security'].schema_path -WarnReason $secWarn),
  (New-SectionStatus -Section 'inventory' -Agent $a4 -SchemaValid ([bool]$schemaByName['inventory'].valid) -SchemaError ([string]$schemaByName['inventory'].error) -ReportPath $paths.inventory -SchemaPath $schemaByName['inventory'].schema_path -WarnReason $invWarn)
)

$servicesSummary=@(); if($sys){ $servicesSummary=@($sys.services | ForEach-Object { "{0}:{1}" -f $_.name,$_.status }) }
$listeningPorts=@(); if($sys){ $listeningPorts=@($sys.ports | Where-Object { $_.listening } | Select-Object -ExpandProperty port) }
$listeningPortsCount=@($listeningPorts).Count
$missingCoreDirs=@(); if($str){ $missingCoreDirs=@($str.missing_core_directories) }
$missingCoreCount=@($missingCoreDirs).Count
$privateKeyCount=if($sec){ [int]$sec.private_key_candidate_count } else { 0 }
$envFileCount=if($sec){ [int]$sec.env_file_count } else { 0 }
$processCount=if($inv){ [int]$inv.running_processes.count } else { 0 }
$inventorySource=if($inv){ [string]$inv.inventory_source } else { 'unknown' }

$latestPath=Join-Path $inventoryRoot 'latest.json'
$previousRun=$null
if(Test-Path -LiteralPath $latestPath){
  try { $previousRun=(Get-Content -LiteralPath $latestPath -Raw | ConvertFrom-Json -Depth 6).latest_run_dir } catch {}
}

$diff=@()
if($previousRun -and (Test-Path -LiteralPath $previousRun)){
  $prevAggCandidates=@(
    (Join-Path $previousRun 'logging\inventory_aggregate.json'),
    (Join-Path $previousRun 'logging\aggregate_reports.json')
  )
  $prevAgg=$prevAggCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
  if($prevAgg){
    $p=Get-Content -LiteralPath $prevAgg -Raw | ConvertFrom-Json -Depth 20
    if($p.summary.missing_core_directories_count -ne $missingCoreCount){ $diff += 'missing_core_directories_count_changed' }
    if($p.summary.env_file_count -ne $envFileCount){ $diff += 'env_file_count_changed' }
    if($p.summary.private_key_candidate_count -ne $privateKeyCount){ $diff += 'private_key_candidate_count_changed' }
    if($p.summary.listening_ports_count -ne $listeningPortsCount){ $diff += 'listening_ports_count_changed' }
    if($p.summary.process_count -ne $processCount){ $diff += 'process_count_changed' }
  }
}

$summaryObj = [pscustomobject]@{
  services = $servicesSummary
  listening_ports = $listeningPorts
  listening_ports_count = $listeningPortsCount
  missing_core_directories = $missingCoreDirs
  missing_core_directories_count = $missingCoreCount
  private_key_candidate_count = $privateKeyCount
  env_file_count = $envFileCount
  process_count = $processCount
  inventory_source = $inventorySource
}

$aggregate = New-Object psobject
$aggregate | Add-Member -NotePropertyName generated_at_utc -NotePropertyValue (UtcNow)
$aggregate | Add-Member -NotePropertyName workspace -NotePropertyValue $Workspace
$aggregate | Add-Member -NotePropertyName output_base -NotePropertyValue $outputBase
$aggregate | Add-Member -NotePropertyName inventory_root -NotePropertyValue $inventoryRoot
$aggregate | Add-Member -NotePropertyName run_dir -NotePropertyValue $runDir
$aggregate | Add-Member -NotePropertyName previous_run_dir -NotePropertyValue $previousRun
$aggregate | Add-Member -NotePropertyName summary -NotePropertyValue $summaryObj
$aggregate | Add-Member -NotePropertyName section_status -NotePropertyValue $sectionStatus
$aggregate | Add-Member -NotePropertyName warning_levels -NotePropertyValue @($warns.ToArray())
$aggregate | Add-Member -NotePropertyName schema_validation -NotePropertyValue $valid
$aggregate | Add-Member -NotePropertyName agent_metrics -NotePropertyValue $metrics
$aggregate | Add-Member -NotePropertyName diff_compact -NotePropertyValue $diff

$aggPath=Join-Path $logDir 'inventory_aggregate.json'
$legacyAggPath=Join-Path $logDir 'aggregate_reports.json'
$aggregate | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $aggPath -Encoding UTF8
Copy-Item -LiteralPath $aggPath -Destination $legacyAggPath -Force

$aggSchema=Join-Path $schemas 'aggregate.schema.json'
$aggValid=$false; $aggErr=$null
try { $aggValid=(Get-Content -LiteralPath $aggPath -Raw | Test-Json -SchemaFile $aggSchema) } catch { $aggErr=$_.Exception.Message }

$mdPath=Join-Path $runDir 'inventory_summary.md'
@(
  '# Vo3lk3r Inventory Summary',
  '',
  "- Generated (UTC): $($aggregate.generated_at_utc)",
  "- Inventory Root: $inventoryRoot",
  "- Run Directory: $runDir",
  "- Previous Run: $previousRun",
  '',
  '## Section Status',
  "- System Health: $((@($sectionStatus | Where-Object { $_.section -eq 'system_health' })[0]).status)",
  "- Structure: $((@($sectionStatus | Where-Object { $_.section -eq 'structure' })[0]).status)",
  "- Security: $((@($sectionStatus | Where-Object { $_.section -eq 'security' })[0]).status)",
  "- Inventory: $((@($sectionStatus | Where-Object { $_.section -eq 'inventory' })[0]).status)",
  '',
  '## Summary',
  "- Services: $($servicesSummary -join ', ')",
  "- Listening Ports: $($listeningPorts -join ', ')",
  "- Missing Core Dirs: $($missingCoreDirs -join ', ')",
  "- Private Key Candidates Outside .ssh: $privateKeyCount",
  "- .env File Count: $envFileCount",
  "- Process Count: $processCount",
  "- Inventory Source: $inventorySource",
  '',
  '## Validation',
  "- Aggregate Schema Valid: $aggValid",
  "- Aggregate Schema Error: $aggErr",
  '',
  '## Diff',
  "- Changes: $($diff -join ', ')",
  '',
  '## Safety',
  '- No destructive actions',
  '- No network operations',
  '- No secret values in report outputs'
) | Set-Content -LiteralPath $mdPath -Encoding UTF8

$htmlPath=Join-Path $runDir 'inventory_summary.html'
@(
  '<!doctype html>',
  '<html><head><meta charset="utf-8"><title>Vo3lk3r Inventory Summary</title></head><body>',
  '<h1>Vo3lk3r Inventory Summary</h1>',
  "<p><b>Generated (UTC):</b> $($aggregate.generated_at_utc)</p>",
  "<p><b>Inventory Root:</b> $inventoryRoot</p>",
  "<p><b>Run Directory:</b> $runDir</p>",
  '<ul>',
  "<li>Services: $($servicesSummary -join ', ')</li>",
  "<li>Listening Ports: $($listeningPorts -join ', ')</li>",
  "<li>Missing Core Dirs: $($missingCoreDirs -join ', ')</li>",
  "<li>Private Key Candidates Outside .ssh: $privateKeyCount</li>",
  "<li>.env File Count: $envFileCount</li>",
  "<li>Process Count: $processCount</li>",
  "<li>Inventory Source: $inventorySource</li>",
  '</ul>',
  "<p><b>Aggregate Schema Valid:</b> $aggValid</p>",
  "<p><b>Diff:</b> $($diff -join ', ')</p>",
  '</body></html>'
) | Set-Content -LiteralPath $htmlPath -Encoding UTF8

$allReports=Get-ChildItem -LiteralPath $runDir -Recurse -File
$hashRows=@(); foreach($f in $allReports){ $h=Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256; $hashRows += [ordered]@{file=$f.FullName;sha256=$h.Hash} }
$chkPath=Join-Path $logDir 'checksums.json'
$hashRows | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $chkPath -Encoding UTF8

$sigPath=Join-Path $logDir 'signature_placeholder.json'
[ordered]@{algorithm='SHA256';signature='PENDING';generated_at_utc=(UtcNow);hash_file=$chkPath} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $sigPath -Encoding UTF8

$trend=Join-Path $inventoryRoot 'env_count_trend.csv'
[ordered]@{timestamp_utc=(UtcNow);run_dir=$runDir;env_file_count=$envFileCount} | Export-Csv -LiteralPath $trend -NoTypeInformation -Append -Encoding UTF8

$utfRows=@(); foreach($f in $allReports){ $utfRows += [ordered]@{file=$f.FullName;utf8_bom=(Test-Utf8Bom $f.FullName)} }
$utfPath=Join-Path $logDir 'utf8_normalization.json'
$utfRows | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $utfPath -Encoding UTF8

$metricsPath=Join-Path $logDir 'agent_metrics.json'
$metrics | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $metricsPath -Encoding UTF8

$schemaValidPath=Join-Path $logDir 'schema_validation.json'
[ordered]@{reports=$valid;aggregate=[ordered]@{valid=$aggValid;error=$aggErr}} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $schemaValidPath -Encoding UTF8

$sectionStatusPath=Join-Path $logDir 'section_status.json'
$sectionStatus | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $sectionStatusPath -Encoding UTF8

$diffPath=Join-Path $logDir 'diff_compact.json'
[ordered]@{changes=$diff} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $diffPath -Encoding UTF8

$latestObj=[ordered]@{
  updated_at_utc=(UtcNow)
  workspace=$Workspace
  output_base=$outputBase
  inventory_root=$inventoryRoot
  latest_run_dir=$runDir
  aggregate_report=$aggPath
  summary_markdown=$mdPath
  summary_html=$htmlPath
  section_status=$sectionStatusPath
}
$latestObj | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $latestPath -Encoding UTF8

# Keep current/ mirror for stable consumers.
Copy-Item -LiteralPath $aggPath -Destination (Join-Path $currentRoot 'inventory_aggregate.json') -Force
Copy-Item -LiteralPath $mdPath -Destination (Join-Path $currentRoot 'inventory_summary.md') -Force
Copy-Item -LiteralPath $htmlPath -Destination (Join-Path $currentRoot 'inventory_summary.html') -Force
Copy-Item -LiteralPath $schemaValidPath -Destination (Join-Path $currentRoot 'schema_validation.json') -Force
Copy-Item -LiteralPath $sectionStatusPath -Destination (Join-Path $currentRoot 'section_status.json') -Force
foreach($k in $paths.Keys){
  if(Test-Path -LiteralPath $paths[$k] -PathType Leaf){
    Copy-Item -LiteralPath $paths[$k] -Destination (Join-Path $currentRoot (Split-Path -Leaf $paths[$k])) -Force
  } else {
    Add-RunLog $runLog ("missing report not mirrored to current/: {0}" -f $paths[$k])
  }
}

Add-RunLog $runLog ("UTC_END={0}" -f (UtcNow))

[ordered]@{
  inventory_root=$inventoryRoot
  run_dir=$runDir
  aggregate_report=$aggPath
  summary_markdown=$mdPath
  summary_html=$htmlPath
  latest_pointer=$latestPath
  section_status=$sectionStatusPath
} | ConvertTo-Json -Depth 8
