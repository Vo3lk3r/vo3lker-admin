[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return $null
  }
  try {
    return Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -Depth 50
  } catch {
    return $null
  }
}

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 20)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Normalize-List {
  param($Value)
  if ($null -eq $Value) { return @() }
  if ($Value -is [string]) { return @($Value) }
  return @($Value)
}

function Get-JsonProp {
  param(
    $Object,
    [string]$Name,
    $Default = $null
  )
  if ($null -eq $Object) { return $Default }
  $prop = $Object.PSObject.Properties[$Name]
  if ($null -eq $prop) { return $Default }
  return $prop.Value
}

function New-RegistryEntry {
  param(
    [string]$Id,
    [string]$Name,
    [string]$Kind,
    [string]$Role,
    [string]$Purpose,
    [string]$Status,
    [string]$Risk,
    [string]$SourcePath,
    [string]$Entrypoint,
    [object[]]$Capabilities,
    [object[]]$AllowedTools,
    [object[]]$AllowedActions,
    [string]$InputContract,
    [string]$OutputContract,
    [string]$Network,
    [string]$Sandbox,
    [string]$Destructive,
    [object[]]$IntegratedWith,
    [hashtable]$Metadata
  )

  [pscustomobject]@{
    id = $Id
    name = $Name
    kind = $Kind
    role = $Role
    purpose = $Purpose
    status = $Status
    risk_level = $Risk
    source_path = $SourcePath
    entrypoint = $Entrypoint
    capabilities = @($Capabilities | Where-Object { $_ })
    allowed_tools = @($AllowedTools | Where-Object { $_ })
    allowed_actions = @($AllowedActions | Where-Object { $_ })
    input_contract = $InputContract
    output_contract = $OutputContract
    execution_policy = [pscustomobject]@{
      network = $Network
      sandbox = $Sandbox
      destructive = $Destructive
    }
    integrated_with = @($IntegratedWith | Where-Object { $_ })
    metadata = [pscustomobject]$Metadata
  }
}

if (-not (Test-Path -LiteralPath $Workspace -PathType Container)) {
  throw "Workspace missing: $Workspace"
}

$configPath = Join-Path $Workspace "01_CORE\agent_registry\agent_registry_config.json"
$config = Read-JsonFile -Path $configPath
if ($null -eq $config) {
  throw "Missing or invalid agent registry config: $configPath"
}

$dataRoot = Join-Path $Workspace $config.data_root
$currentPath = Join-Path $dataRoot "current_registry.json"
$summaryPath = Join-Path $dataRoot "registry_summary.json"
$latestPath = Join-Path $dataRoot "latest.json"
$historyPath = Join-Path $dataRoot $config.history_file
$runStamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$generatedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
$entries = New-Object System.Collections.Generic.List[object]
$errors = New-Object System.Collections.Generic.List[string]

$runtimeAgentsDir = Join-Path $Workspace $config.sources.runtime_agents_dir
if (Test-Path -LiteralPath $runtimeAgentsDir -PathType Container) {
  foreach ($dir in @(Get-ChildItem -LiteralPath $runtimeAgentsDir -Directory)) {
    $agentJson = Join-Path $dir.FullName "agent.json"
    if (-not (Test-Path -LiteralPath $agentJson -PathType Leaf)) { continue }
    $raw = Read-JsonFile -Path $agentJson
    if ($null -eq $raw) {
      $errors.Add("invalid_runtime_agent_json:$agentJson") | Out-Null
      continue
    }
    $entrypoint = if ($raw.entrypoint) { Join-Path $dir.FullName $raw.entrypoint } else { $null }
    $agentId = Get-JsonProp -Object $raw -Name "agent_id" -Default $dir.Name
    $agentName = Get-JsonProp -Object $raw -Name "name" -Default $agentId
    $agentRole = Get-JsonProp -Object $raw -Name "role" -Default "runtime"
    $agentPurpose = Get-JsonProp -Object $raw -Name "purpose" -Default "runtime agent"
    $riskCeiling = Get-JsonProp -Object $raw -Name "risk_ceiling" -Default "medium"
    $allowedActions = Normalize-List -Value (Get-JsonProp -Object $raw -Name "allowed_actions")
    $entries.Add((New-RegistryEntry `
      -Id $agentId `
      -Name $agentName `
      -Kind "runtime_agent" `
      -Role $agentRole `
      -Purpose $agentPurpose `
      -Status "registered" `
      -Risk $riskCeiling `
      -SourcePath $agentJson `
      -Entrypoint $entrypoint `
      -Capabilities $allowedActions `
      -AllowedTools @() `
      -AllowedActions $allowedActions `
      -InputContract "task payload via orchestrator or direct runtime invocation" `
      -OutputContract "agent result, logs, and status update" `
      -Network "off_by_default" `
      -Sandbox "workspace" `
      -Destructive "approval_required" `
      -IntegratedWith @("orchestrator_core", "state_engine", "monitoring") `
      -Metadata @{
        version = Get-JsonProp -Object $raw -Name "version"
        generated_at = Get-JsonProp -Object $raw -Name "generated_at"
      })) | Out-Null
  }

  foreach ($file in @(Get-ChildItem -LiteralPath $runtimeAgentsDir -File -Filter *.json | Where-Object { $_.Name -ne "agents.json" })) {
    $raw = Read-JsonFile -Path $file.FullName
    if ($null -eq $raw) {
      $errors.Add("invalid_runtime_singleton_json:$($file.FullName)") | Out-Null
      continue
    }
    $agentId = Get-JsonProp -Object $raw -Name "agent_id" -Default (Get-JsonProp -Object $raw -Name "id" -Default ([System.IO.Path]::GetFileNameWithoutExtension($file.Name)))
    $entries.Add((New-RegistryEntry `
      -Id $agentId `
      -Name (Get-JsonProp -Object $raw -Name "name" -Default $agentId) `
      -Kind "runtime_agent" `
      -Role (Get-JsonProp -Object $raw -Name "role" -Default "specialist") `
      -Purpose (Get-JsonProp -Object $raw -Name "purpose" -Default "specialized agent") `
      -Status (Get-JsonProp -Object $raw -Name "state" -Default (Get-JsonProp -Object $raw -Name "status" -Default "registered")) `
      -Risk (Get-JsonProp -Object $raw -Name "risk_ceiling" -Default "medium") `
      -SourcePath $file.FullName `
      -Entrypoint $null `
      -Capabilities (Normalize-List -Value (Get-JsonProp -Object $raw -Name "capabilities")) `
      -AllowedTools (Normalize-List -Value (Get-JsonProp -Object $raw -Name "tools")) `
      -AllowedActions @() `
      -InputContract "domain-specific input payload" `
      -OutputContract "domain-specific artifact or report" `
      -Network "off_by_default" `
      -Sandbox "workspace" `
      -Destructive "approval_required" `
      -IntegratedWith @("orchestrator_core") `
      -Metadata @{ raw_keys = @($raw.PSObject.Properties.Name) })) | Out-Null
  }
}

$templateDir = Join-Path $Workspace $config.sources.template_agents_dir
if (Test-Path -LiteralPath $templateDir -PathType Container) {
  foreach ($file in @(Get-ChildItem -LiteralPath $templateDir -File -Filter *.json)) {
    $raw = Read-JsonFile -Path $file.FullName
    if ($null -eq $raw) {
      $errors.Add("invalid_template_json:$($file.FullName)") | Out-Null
      continue
    }
    $permissions = Get-JsonProp -Object $raw -Name "permissions" -Default ([pscustomobject]@{})
    $agentName = Get-JsonProp -Object $raw -Name "agent_name" -Default ([System.IO.Path]::GetFileNameWithoutExtension($file.Name))
    $templateId = "template/" + $agentName
    $templateNetwork = Get-JsonProp -Object $permissions -Name "network" -Default "off"
    $templateSandbox = Get-JsonProp -Object $permissions -Name "sandbox" -Default "workspace"
    $templateDestructive = Get-JsonProp -Object $permissions -Name "destructive" -Default "approval_required"
    $entries.Add((New-RegistryEntry `
      -Id $templateId `
      -Name $agentName `
      -Kind "template_agent" `
      -Role "template" `
      -Purpose (Get-JsonProp -Object $raw -Name "purpose" -Default "agent template") `
      -Status "template" `
      -Risk "low" `
      -SourcePath $file.FullName `
      -Entrypoint $null `
      -Capabilities (Normalize-List -Value (Get-JsonProp -Object $raw -Name "tools")) `
      -AllowedTools (Normalize-List -Value (Get-JsonProp -Object $raw -Name "tools")) `
      -AllowedActions @() `
      -InputContract "blueprint request or agent generation request" `
      -OutputContract "agent template or prompt artifact" `
      -Network $templateNetwork `
      -Sandbox $templateSandbox `
      -Destructive $templateDestructive `
      -IntegratedWith @("agent_factory") `
      -Metadata @{})) | Out-Null
  }
}

$packAgentDir = Join-Path $Workspace $config.sources.pack_agents_dir
if (Test-Path -LiteralPath $packAgentDir -PathType Container) {
  foreach ($file in @(Get-ChildItem -LiteralPath $packAgentDir -File -Filter *.txt)) {
    $agentId = [System.IO.Path]::GetFileNameWithoutExtension($file.Name)
    $role = $agentId -replace "_agent$", ""
    $entries.Add((New-RegistryEntry `
      -Id $agentId `
      -Name $agentId `
      -Kind "pack_role" `
      -Role $role `
      -Purpose "internal runner role prompt" `
      -Status "available" `
      -Risk "low" `
      -SourcePath $file.FullName `
      -Entrypoint $null `
      -Capabilities @($role) `
      -AllowedTools @("runner_pack") `
      -AllowedActions @("plan", "guard", "execute", "telemetry", "trust") `
      -InputContract "task plan or runner prompt context" `
      -OutputContract "prompt-guided role behavior in runner pack" `
      -Network "off_by_default" `
      -Sandbox "workspace" `
      -Destructive "approval_required" `
      -IntegratedWith @("autopilot_engine", "vo3lkr_runner_pack") `
      -Metadata @{})) | Out-Null
  }
}

$runnerIndexPath = Join-Path $Workspace $config.sources.runner_index
$runnerIndex = Read-JsonFile -Path $runnerIndexPath
foreach ($runner in @(Normalize-List -Value $runnerIndex)) {
  if ($null -eq $runner) { continue }
  $runnerId = Get-JsonProp -Object $runner -Name "id"
  if (-not $runnerId) { continue }
  $runnerRole = Get-JsonProp -Object $runner -Name "role" -Default "runner"
  $runnerRisk = if ($runnerRole -eq "guard") { "low" } elseif ($runnerRole -eq "patch") { "medium" } else { "medium" }
  $scriptPath = Join-Path (Join-Path $Workspace $config.sources.runner_scripts_dir) ($runnerId + ".ps1")
  $entries.Add((New-RegistryEntry `
    -Id $runnerId `
    -Name $runnerId `
    -Kind "runner" `
    -Role $runnerRole `
    -Purpose "system runner endpoint" `
    -Status (Get-JsonProp -Object $runner -Name "state" -Default "idle") `
    -Risk $runnerRisk `
    -SourcePath $runnerIndexPath `
    -Entrypoint $scriptPath `
    -Capabilities @($runnerRole) `
    -AllowedTools @("powershell") `
    -AllowedActions @($runnerRole) `
    -InputContract "runner invocation from orchestrator or operator" `
    -OutputContract "runner execution result and logs" `
    -Network "off_by_default" `
    -Sandbox "workspace" `
    -Destructive "approval_required" `
    -IntegratedWith @("orchestrator_core", "daily_run") `
    -Metadata @{})) | Out-Null
}

$factoryRegistryPath = Join-Path $Workspace $config.sources.factory_registry
$factoryRegistry = Read-JsonFile -Path $factoryRegistryPath
foreach ($item in @(Normalize-List -Value $factoryRegistry)) {
  $blueprint = Get-JsonProp -Object $item -Name "blueprint"
  if ($null -eq $item -or $null -eq $blueprint) { continue }
  $factoryTools = if (Get-JsonProp -Object $item -Name "tools") { Normalize-List -Value (Get-JsonProp -Object (Get-JsonProp -Object $item -Name "tools") -Name "enabled") } else { @() }
  $factorySkills = if (Get-JsonProp -Object $item -Name "skills") { Normalize-List -Value (Get-JsonProp -Object (Get-JsonProp -Object $item -Name "skills") -Name "installed") } else { @() }
  $factoryTestPassed = if (Get-JsonProp -Object $item -Name "test_report") { [bool](Get-JsonProp -Object (Get-JsonProp -Object $item -Name "test_report") -Name "passed" -Default $false) } else { $false }
  $entries.Add((New-RegistryEntry `
    -Id (Get-JsonProp -Object $blueprint -Name "agent_id" -Default (Get-JsonProp -Object $blueprint -Name "name" -Default "factory_agent")) `
    -Name (Get-JsonProp -Object $blueprint -Name "name" -Default "factory_agent") `
    -Kind "factory_agent" `
    -Role (Get-JsonProp -Object $blueprint -Name "role" -Default "generated") `
    -Purpose (((Normalize-List -Value (Get-JsonProp -Object $blueprint -Name "goals")) | Where-Object { $_ }) -join "; ") `
    -Status "generated" `
    -Risk "medium" `
    -SourcePath $factoryRegistryPath `
    -Entrypoint (Get-JsonProp -Object $item -Name "code_path") `
    -Capabilities (Normalize-List -Value (Get-JsonProp -Object $blueprint -Name "goals")) `
    -AllowedTools $factoryTools `
    -AllowedActions @("generate", "deploy", "improve") `
    -InputContract "factory blueprint and deployment request" `
    -OutputContract "generated agent code, memory, and test report" `
    -Network "off_by_default" `
    -Sandbox "workspace" `
    -Destructive "approval_required" `
      -IntegratedWith @("agent_factory", "orchestrator_core") `
      -Metadata @{
      version = Get-JsonProp -Object $blueprint -Name "version"
      created_at = Get-JsonProp -Object $blueprint -Name "created_at"
      installed_skills = $factorySkills
      test_passed = $factoryTestPassed
    })) | Out-Null
}

$entriesArray = @($entries.ToArray() | Sort-Object kind, id)
$duplicateIds = @($entriesArray | Group-Object id | Where-Object { $_.Count -gt 1 } | ForEach-Object { $_.Name })
$missingEntrypoints = @($entriesArray | Where-Object { $_.entrypoint -and (-not (Test-Path -LiteralPath $_.entrypoint)) } | ForEach-Object { $_.id })

$status = "ok"
if ($duplicateIds.Count -gt 0) {
  $status = "fail"
} elseif ($errors.Count -gt 0 -or $missingEntrypoints.Count -gt 0) {
  $status = "warn"
}

$summary = [pscustomobject]@{
  schema_version = "1.0.0"
  generated_at_utc = $generatedAtUtc
  workspace = $Workspace
  status = $status
  counts = [pscustomobject]@{
    total = @($entriesArray).Count
    runtime_agents = @($entriesArray | Where-Object { $_.kind -eq "runtime_agent" }).Count
    template_agents = @($entriesArray | Where-Object { $_.kind -eq "template_agent" }).Count
    pack_roles = @($entriesArray | Where-Object { $_.kind -eq "pack_role" }).Count
    runners = @($entriesArray | Where-Object { $_.kind -eq "runner" }).Count
    factory_agents = @($entriesArray | Where-Object { $_.kind -eq "factory_agent" }).Count
  }
  risks = [pscustomobject]@{
    low = @($entriesArray | Where-Object { $_.risk_level -eq "low" }).Count
    medium = @($entriesArray | Where-Object { $_.risk_level -eq "medium" }).Count
    high = @($entriesArray | Where-Object { $_.risk_level -eq "high" }).Count
  }
  findings = [pscustomobject]@{
    duplicate_ids = $duplicateIds
    missing_entrypoints = $missingEntrypoints
    parse_errors = @($errors.ToArray())
  }
}

$current = [pscustomobject]@{
  schema_version = "1.0.0"
  generated_at_utc = $generatedAtUtc
  registry_status = $status
  summary = $summary
  entries = $entriesArray
}

Write-JsonFile -Path $currentPath -Payload $current -Depth 30
Write-JsonFile -Path $summaryPath -Payload $summary -Depth 12

$historyEntry = [ordered]@{
  recorded_at_utc = $generatedAtUtc
  run_id = "agent_registry_" + $runStamp
  status = $status
  total = @($entriesArray).Count
  duplicate_ids = $duplicateIds
  missing_entrypoints = $missingEntrypoints
}
Add-Content -LiteralPath $historyPath -Value ($historyEntry | ConvertTo-Json -Depth 10 -Compress)

$latest = [pscustomobject]@{
  updated_at_utc = $generatedAtUtc
  current_registry = $currentPath
  registry_summary = $summaryPath
  registry_history = $historyPath
  last_run_id = $historyEntry.run_id
}
Write-JsonFile -Path $latestPath -Payload $latest -Depth 10

if ($status -eq "fail") { exit 2 }
if ($status -eq "warn") { exit 1 }
exit 0
