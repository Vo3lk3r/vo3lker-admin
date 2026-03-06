[CmdletBinding()]
param(
  [string]$Workspace = "",
  [switch]$CreateDraftPr
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Resolve-WorkspaceRoot {
  param([string]$RequestedRoot)

  $candidates = New-Object System.Collections.Generic.List[string]
  if (-not [string]::IsNullOrWhiteSpace($RequestedRoot)) {
    $candidates.Add($RequestedRoot) | Out-Null
  }
  if (-not [string]::IsNullOrWhiteSpace($env:VO3LKR_ROOT)) {
    $candidates.Add($env:VO3LKR_ROOT) | Out-Null
  }
  $candidates.Add($PSScriptRoot) | Out-Null
  if (([string]$PSScriptRoot) -match '\\\.codex\\\.sandbox\\cwd\\' -and (Test-Path -LiteralPath "C:\Users\volke\Vo3lk3r\01_CORE" -PathType Container)) {
    $candidates.Add("C:\Users\volke\Vo3lk3r") | Out-Null
  }

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    try {
      $resolved = (Resolve-Path -LiteralPath $candidate -ErrorAction Stop).Path
      if (Test-Path -LiteralPath (Join-Path $resolved "01_CORE") -PathType Container) {
        return $resolved
      }
    } catch {
      continue
    }
  }

  throw "Workspace root could not be resolved."
}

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

function Resolve-GitHubToken {
  $candidates = @(
    @{ scope = "Process"; name = "GITHUB_TOKEN" },
    @{ scope = "Process"; name = "GH_TOKEN" },
    @{ scope = "User"; name = "GITHUB_TOKEN" },
    @{ scope = "User"; name = "GH_TOKEN" },
    @{ scope = "Machine"; name = "GITHUB_TOKEN" },
    @{ scope = "Machine"; name = "GH_TOKEN" }
  )

  foreach ($candidate in $candidates) {
    $value = [Environment]::GetEnvironmentVariable($candidate.name, $candidate.scope)
    if (-not [string]::IsNullOrWhiteSpace($value)) {
      return [pscustomobject]@{
        token = [string]$value
        source = "{0}:{1}" -f $candidate.scope, $candidate.name
      }
    }
  }

  return [pscustomobject]@{
    token = ""
    source = "missing"
  }
}

function Invoke-Git {
  param(
    [Parameter(Mandatory = $true)]
    [string[]]$Args
  )

  $output = @(& git @Args 2>&1)
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
  return [pscustomobject]@{
    exit_code = $exitCode
    success = ($exitCode -eq 0)
    output = @($output | ForEach-Object { $_.ToString() })
  }
}

function Convert-RemoteUrlToRepoInfo {
  param([string]$RemoteUrl)

  if ([string]::IsNullOrWhiteSpace($RemoteUrl)) {
    return $null
  }

  if ($RemoteUrl -match '^https://github\.com/([^/]+)/([^/]+?)(?:\.git)?$') {
    return [pscustomobject]@{
      host = "github.com"
      owner = $matches[1]
      repo = $matches[2]
    }
  }

  if ($RemoteUrl -match '^git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$') {
    return [pscustomobject]@{
      host = "github.com"
      owner = $matches[1]
      repo = $matches[2]
    }
  }

  return $null
}

function New-ApiCheck {
  param(
    [string]$Name,
    [string]$Status,
    [string]$Message,
    [string]$Path = "",
    [int]$HttpStatus = 0
  )

  return [pscustomobject]@{
    name = $Name
    status = $Status
    message = $Message
    path = $Path
    http_status = $HttpStatus
  }
}

function Invoke-GitHubApi {
  param(
    [Parameter(Mandatory = $true)]
    [string]$Method,
    [Parameter(Mandatory = $true)]
    [string]$Path,
    [string]$Token,
    $Body = $null
  )

  $headers = @{
    Authorization = "Bearer $Token"
    Accept = "application/vnd.github+json"
    "User-Agent" = "vo3lkr-github-pr-prep"
    "X-GitHub-Api-Version" = "2022-11-28"
  }

  $uri = "https://api.github.com$Path"
  $responseHeaders = $null

  try {
    if ($null -eq $Body) {
      $content = Invoke-RestMethod -Method $Method -Uri $uri -Headers $headers -ResponseHeadersVariable responseHeaders -TimeoutSec 30 -ErrorAction Stop
    } else {
      $jsonBody = $Body | ConvertTo-Json -Depth 20
      $content = Invoke-RestMethod -Method $Method -Uri $uri -Headers $headers -Body $jsonBody -ContentType "application/json" -ResponseHeadersVariable responseHeaders -TimeoutSec 30 -ErrorAction Stop
    }

    $statusCode = 200
    if ($responseHeaders -and $responseHeaders.PSObject.Properties.Name -contains "StatusCode") {
      $statusCode = [int]$responseHeaders.StatusCode
    }

    return [pscustomobject]@{
      ok = $true
      status_code = $statusCode
      content = $content
      error = ""
    }
  } catch {
    $statusCode = 0
    $errorMessage = $_.Exception.Message
    $response = $null
    if ($_.Exception.PSObject.Properties.Name -contains "Response") {
      $response = $_.Exception.Response
    }
    if ($response -and $response.StatusCode) {
      try {
        $statusCode = [int]$response.StatusCode
      } catch {
        $statusCode = 0
      }
    }

    return [pscustomobject]@{
      ok = $false
      status_code = $statusCode
      content = $null
      error = $errorMessage
    }
  }
}

function Get-DefaultPrTitle {
  param(
    [string]$Branch,
    $ReleasePrep
  )

  if ($ReleasePrep -and $ReleasePrep.commit_message) {
    return [string]$ReleasePrep.commit_message
  }

  $normalized = ($Branch -replace '^[^/]+/', '') -replace '[-_]+', ' '
  $normalized = $normalized.Trim()
  if ([string]::IsNullOrWhiteSpace($normalized)) {
    return "VO3LK3R update"
  }
  return $normalized.Substring(0,1).ToUpperInvariant() + $normalized.Substring(1)
}

function Get-PrBody {
  param(
    [string]$Branch,
    [string]$RemoteUrl,
    $ReleaseGate,
    $ReleasePrep,
    [string]$HeadSha
  )

  $lines = @(
    "## Summary",
    "",
    "- Branch: $Branch",
    "- Remote: $RemoteUrl",
    "- Head SHA: $HeadSha",
    "- Release gate: $(if ($ReleaseGate) { $ReleaseGate.status } else { 'unknown' })",
    "- Dev-agent status: $(if ($ReleasePrep) { $ReleasePrep.dev_agent_status } else { 'unknown' })",
    "- Verify status: $(if ($ReleasePrep) { $ReleasePrep.verify_status } else { 'unknown' })",
    "",
    "## Validation",
    "",
    '- `run_dev_agent_release_gate.ps1`',
    '- `run_dev_agent_stage_plan.ps1`',
    '- `run_dev_agent_release_prep.ps1`',
    "",
    "## Notes",
    "",
    "- Generated from local VO3LK3R GitHub PR prep.",
    "- No auto-merge or destructive GitHub operations were performed."
  )

  return ($lines -join "`n")
}

function Get-BaseBranchCandidates {
  param($RepoApiContent)

  $candidates = New-Object System.Collections.Generic.List[string]
  if ($RepoApiContent -and $RepoApiContent.default_branch) {
    $candidates.Add([string]$RepoApiContent.default_branch) | Out-Null
  }
  foreach ($fallback in @("master", "main")) {
    if (-not $candidates.Contains($fallback)) {
      $candidates.Add($fallback) | Out-Null
    }
  }
  return @($candidates)
}

function Get-OverallStatus {
  param(
    $ApiChecks,
    [string]$ReleaseGateStatus,
    [bool]$ExistingPr,
    [bool]$CreateDraftRequested,
    [bool]$CreatedDraftPr
  )

  if (@($ApiChecks | Where-Object { $_.status -eq "BLOCK" }).Count -gt 0) {
    return "BLOCK"
  }

  if ($ReleaseGateStatus -ne "PASS") {
    return "WARN"
  }

  if ($ExistingPr -and -not $CreatedDraftPr) {
    return "WARN"
  }

  return "PASS"
}

function Get-NextAction {
  param(
    [string]$OverallStatus,
    [string]$ReleaseGateStatus,
    [bool]$ExistingPr,
    [bool]$CreateDraftRequested,
    $CreatedPr
  )

  if ($OverallStatus -eq "BLOCK") {
    return "Resolve GitHub token, remote, repo, or branch API issues and rerun .\\run_github_pr_prep.ps1."
  }

  if ($ExistingPr -and $CreatedPr) {
    return "Draft PR was created; review it on GitHub and continue with normal review flow."
  }

  if ($ExistingPr) {
    return "An open PR already exists for this branch; review and update that PR instead of creating a new one."
  }

  if ($ReleaseGateStatus -ne "PASS") {
    return "Bring the local release gate back to PASS before treating this branch as PR-ready."
  }

  if ($CreateDraftRequested -and -not $CreatedPr) {
    return "Draft PR creation was requested but not completed; inspect API checks and rerun after fixing blockers."
  }

  return "Branch is PR-ready. Rerun with -CreateDraftPr to create a draft PR, or open the PR manually."
}

function Convert-ReportToMarkdown {
  param($Payload)

  $lines = @(
    "# VO3LK3R GitHub PR Prep",
    "",
    "- checked_at_utc: $($Payload.checked_at_utc)",
    "- status: $($Payload.status)",
    "- remote_url: $($Payload.remote_url)",
    "- owner_repo: $($Payload.owner)/$($Payload.repo)",
    "- branch: $($Payload.branch)",
    "- release_gate_status: $($Payload.release_gate_status)",
    "- next_action: $($Payload.next_action)",
    ""
  )

  if ($Payload.existing_pr.exists) {
    $lines += "- existing_pr: #$($Payload.existing_pr.number) $($Payload.existing_pr.url)"
  } else {
    $lines += "- existing_pr: no open PR"
  }

  if ($Payload.created_pr.exists) {
    $lines += "- created_pr: #$($Payload.created_pr.number) $($Payload.created_pr.url)"
  }

  $lines += ""
  $lines += "| check | status | http | message |"
  $lines += "|---|---|---:|---|"
  foreach ($check in $Payload.api_checks) {
    $lines += "| $($check.name) | $($check.status) | $($check.http_status) | $($check.message) |"
  }

  return ($lines -join "`n")
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$latestPath = Join-Path $dataRoot "github_pr_latest.json"
$reportMdPath = Join-Path $dataRoot "github_pr_report.md"
$releaseGatePath = Join-Path $dataRoot "release_gate_latest.json"
$releasePrepPath = Join-Path $dataRoot "release_prep.json"

$releaseGate = Read-JsonFile -Path $releaseGatePath
$releasePrep = Read-JsonFile -Path $releasePrepPath
$releaseGateStatus = if ($releaseGate) { [string]$releaseGate.status } else { "unknown" }

$branchRes = Invoke-Git -Args @("branch", "--show-current")
$remoteRes = Invoke-Git -Args @("remote", "get-url", "origin")
$shaRes = Invoke-Git -Args @("rev-parse", "HEAD")
$apiChecks = New-Object System.Collections.Generic.List[object]

$branch = if ($branchRes.success) { ($branchRes.output -join "").Trim() } else { "" }
if ([string]::IsNullOrWhiteSpace($branch)) {
  $apiChecks.Add((New-ApiCheck -Name "git_branch" -Status "BLOCK" -Message "Current branch could not be determined.")) | Out-Null
} else {
  $apiChecks.Add((New-ApiCheck -Name "git_branch" -Status "PASS" -Message "Current branch resolved.")) | Out-Null
}

$remoteUrl = if ($remoteRes.success) { ($remoteRes.output -join "").Trim() } else { "" }
$repoInfo = Convert-RemoteUrlToRepoInfo -RemoteUrl $remoteUrl
if (-not $repoInfo) {
  $apiChecks.Add((New-ApiCheck -Name "remote_origin" -Status "BLOCK" -Message "Origin remote could not be parsed as a GitHub owner/repo.")) | Out-Null
} else {
  $apiChecks.Add((New-ApiCheck -Name "remote_origin" -Status "PASS" -Message "Origin remote resolved to GitHub owner/repo.")) | Out-Null
}

$tokenInfo = Resolve-GitHubToken
$token = [string]$tokenInfo.token
if ([string]::IsNullOrWhiteSpace($token)) {
  $apiChecks.Add((New-ApiCheck -Name "github_token" -Status "BLOCK" -Message "Neither GITHUB_TOKEN nor GH_TOKEN is available in process, user, or machine environment.")) | Out-Null
} else {
  $apiChecks.Add((New-ApiCheck -Name "github_token" -Status "PASS" -Message "GitHub token resolved from $($tokenInfo.source).")) | Out-Null
}

$repoApi = $null
$branchApi = $null
$prApi = $null
$createdPrApi = $null
$existingPr = $null

if (@($apiChecks | Where-Object { $_.status -eq "BLOCK" }).Count -eq 0) {
  $repoApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)" -Token $token
  if ($repoApi.ok) {
    $apiChecks.Add((New-ApiCheck -Name "repo_api" -Status "PASS" -Message "GitHub repo API reachable." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)" -HttpStatus $repoApi.status_code)) | Out-Null
  } else {
    $apiChecks.Add((New-ApiCheck -Name "repo_api" -Status "BLOCK" -Message $repoApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)" -HttpStatus $repoApi.status_code)) | Out-Null
  }
}

if ($repoApi -and $repoApi.ok -and -not [string]::IsNullOrWhiteSpace($branch)) {
  $encodedBranch = [uri]::EscapeDataString($branch)
  $branchApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/branches/$encodedBranch" -Token $token
  if ($branchApi.ok) {
    $apiChecks.Add((New-ApiCheck -Name "branch_api" -Status "PASS" -Message "Remote branch exists." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/branches/$encodedBranch" -HttpStatus $branchApi.status_code)) | Out-Null
  } else {
    $apiChecks.Add((New-ApiCheck -Name "branch_api" -Status "BLOCK" -Message $branchApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/branches/$encodedBranch" -HttpStatus $branchApi.status_code)) | Out-Null
  }
}

if ($repoApi -and $repoApi.ok -and -not [string]::IsNullOrWhiteSpace($branch)) {
  $headSpec = [uri]::EscapeDataString("$($repoInfo.owner):$branch")
  $prApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls?state=open&head=$headSpec" -Token $token
  if ($prApi.ok) {
    $apiChecks.Add((New-ApiCheck -Name "pulls_api" -Status "PASS" -Message "Open PR query succeeded." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls?state=open&head=$headSpec" -HttpStatus $prApi.status_code)) | Out-Null
    $existingPrList = @($prApi.content)
    if (@($existingPrList).Count -gt 0) {
      $existingPr = $existingPrList[0]
    }
  } else {
    $apiChecks.Add((New-ApiCheck -Name "pulls_api" -Status "BLOCK" -Message $prApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls?state=open&head=$headSpec" -HttpStatus $prApi.status_code)) | Out-Null
  }
}

$createdPr = $null
if ($CreateDraftPr -and $releaseGateStatus -eq "PASS" -and -not $existingPr -and @($apiChecks | Where-Object { $_.status -eq "BLOCK" }).Count -eq 0) {
  $title = Get-DefaultPrTitle -Branch $branch -ReleasePrep $releasePrep
  $body = Get-PrBody -Branch $branch -RemoteUrl $remoteUrl -ReleaseGate $releaseGate -ReleasePrep $releasePrep -HeadSha (($shaRes.output -join "").Trim())
  $headRef = "$($repoInfo.owner):$branch"
  $baseCandidates = Get-BaseBranchCandidates -RepoApiContent $repoApi.content
  $lastCreateError = $null
  $attemptedBases = New-Object System.Collections.Generic.List[string]

  foreach ($baseBranch in $baseCandidates) {
    $attemptedBases.Add($baseBranch) | Out-Null
    $createdPrApi = Invoke-GitHubApi -Method "POST" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls" -Token $token -Body @{
      title = $title
      head = $headRef
      base = $baseBranch
      body = $body
      draft = $true
    }

    if ($createdPrApi.ok) {
      $apiChecks.Add((New-ApiCheck -Name "create_draft_pr" -Status "PASS" -Message "Draft PR created against base '$baseBranch'." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls" -HttpStatus $createdPrApi.status_code)) | Out-Null
      $createdPr = $createdPrApi.content
      break
    }

    $lastCreateError = $createdPrApi
  }

  if (-not $createdPr) {
    $message = if ($lastCreateError) { $lastCreateError.error } else { "Draft PR creation failed." }
    $message = "{0} Tried base branches: {1}." -f $message, (@($attemptedBases) -join ", ")
    $statusCode = if ($lastCreateError) { $lastCreateError.status_code } else { 0 }
    $apiChecks.Add((New-ApiCheck -Name "create_draft_pr" -Status "BLOCK" -Message $message -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls" -HttpStatus $statusCode)) | Out-Null
  }
}

if ($CreateDraftPr -and $releaseGateStatus -ne "PASS") {
  $apiChecks.Add((New-ApiCheck -Name "create_draft_pr" -Status "WARN" -Message "Draft PR creation skipped because release gate is not PASS.")) | Out-Null
}

if ($CreateDraftPr -and $existingPr) {
  $apiChecks.Add((New-ApiCheck -Name "create_draft_pr" -Status "WARN" -Message "Draft PR creation skipped because an open PR already exists for this branch.")) | Out-Null
}

$overallStatus = Get-OverallStatus -ApiChecks $apiChecks -ReleaseGateStatus $releaseGateStatus -ExistingPr ([bool]$existingPr) -CreateDraftRequested ([bool]$CreateDraftPr) -CreatedDraftPr ([bool]$createdPr)
$checkedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  checked_at_utc = $checkedAtUtc
  status = $overallStatus
  create_draft_pr = [bool]$CreateDraftPr
  remote_url = $remoteUrl
  owner = if ($repoInfo) { $repoInfo.owner } else { $null }
  repo = if ($repoInfo) { $repoInfo.repo } else { $null }
  branch = $branch
  head_sha = if ($shaRes.success) { ($shaRes.output -join "").Trim() } else { $null }
  token_source = [string]$tokenInfo.source
  release_gate_status = $releaseGateStatus
  release_gate_next_action = if ($releaseGate -and $releaseGate.next_action) { [string]$releaseGate.next_action } else { "" }
  existing_pr = [pscustomobject]@{
    exists = [bool]$existingPr
    number = if ($existingPr) { [int]$existingPr.number } else { $null }
    url = if ($existingPr) { [string]$existingPr.html_url } else { $null }
    title = if ($existingPr) { [string]$existingPr.title } else { $null }
    draft = if ($existingPr) { [bool]$existingPr.draft } else { $false }
  }
  created_pr = [pscustomobject]@{
    exists = [bool]$createdPr
    number = if ($createdPr) { [int]$createdPr.number } else { $null }
    url = if ($createdPr) { [string]$createdPr.html_url } else { $null }
    title = if ($createdPr) { [string]$createdPr.title } else { $null }
    draft = if ($createdPr) { [bool]$createdPr.draft } else { $false }
  }
  api_checks = $apiChecks
  next_action = Get-NextAction -OverallStatus $overallStatus -ReleaseGateStatus $releaseGateStatus -ExistingPr ([bool]$existingPr) -CreateDraftRequested ([bool]$CreateDraftPr) -CreatedPr $createdPr
}

Write-JsonFile -Path $latestPath -Payload $payload -Depth 20
Set-Content -LiteralPath $reportMdPath -Encoding UTF8 -Value (Convert-ReportToMarkdown -Payload $payload)

$payload | ConvertTo-Json -Depth 20
if ($overallStatus -eq "BLOCK") { exit 2 }
if ($overallStatus -eq "WARN") { exit 1 }
exit 0
