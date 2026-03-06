[CmdletBinding()]
param(
  [string]$Workspace = "",
  [int]$PrNumber = 0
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
    "User-Agent" = "vo3lkr-github-pr-status"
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

function Get-ReviewSummary {
  param($Reviews)

  $summary = [ordered]@{
    approved = 0
    changes_requested = 0
    commented = 0
    dismissed = 0
  }

  foreach ($review in @($Reviews)) {
    switch ([string]$review.state) {
      "APPROVED" { $summary.approved++ }
      "CHANGES_REQUESTED" { $summary.changes_requested++ }
      "COMMENTED" { $summary.commented++ }
      "DISMISSED" { $summary.dismissed++ }
    }
  }

  return [pscustomobject]$summary
}

function Get-ChecksRollup {
  param($CheckRuns)

  $result = [ordered]@{
    total = @($CheckRuns).Count
    success = 0
    pending = 0
    failed = 0
    neutral = 0
  }

  foreach ($run in @($CheckRuns)) {
    $conclusion = [string]$run.conclusion
    $status = [string]$run.status
    if ($status -ne "completed") {
      $result.pending++
      continue
    }
    switch ($conclusion) {
      "success" { $result.success++ }
      "neutral" { $result.neutral++ }
      "skipped" { $result.neutral++ }
      default { $result.failed++ }
    }
  }

  return [pscustomobject]$result
}

function Get-CommitStateRollup {
  param($Statuses)

  if (-not $Statuses) {
    return [pscustomobject]@{
      state = "unknown"
      total = 0
    }
  }

  return [pscustomobject]@{
    state = [string]$Statuses.state
    total = @($Statuses.statuses).Count
  }
}

function Get-OverallStatus {
  param(
    $ApiChecks,
    $Pr,
    $ReviewSummary,
    $ChecksSummary,
    $CommitStatus,
    [string]$ReleaseGateStatus
  )

  if (@($ApiChecks | Where-Object { $_.status -eq "BLOCK" }).Count -gt 0) {
    return "BLOCK"
  }

  if ($ReleaseGateStatus -ne "PASS") {
    return "WARN"
  }

  if ($Pr -and [string]$Pr.state -ne "open") {
    return "WARN"
  }

  if ($ReviewSummary.changes_requested -gt 0) {
    return "WARN"
  }

  if ($ChecksSummary.failed -gt 0) {
    return "WARN"
  }

  if ($ChecksSummary.pending -gt 0) {
    return "WARN"
  }

  if ($CommitStatus.state -in @("failure", "error", "pending")) {
    return "WARN"
  }

  return "PASS"
}

function Get-NextAction {
  param(
    [string]$OverallStatus,
    $Pr,
    $ReviewSummary,
    $ChecksSummary,
    $CommitStatus,
    [string]$ReleaseGateStatus
  )

  if ($OverallStatus -eq "BLOCK") {
    return "Resolve GitHub token, repo, PR lookup, or status API issues and rerun .\\run_github_pr_status.ps1."
  }

  if ($ReleaseGateStatus -ne "PASS") {
    return "Bring the local release gate back to PASS before treating the PR as merge-ready."
  }

  if ($ReviewSummary.changes_requested -gt 0) {
    return "Address requested review changes and rerun .\\run_github_pr_status.ps1."
  }

  if ($ChecksSummary.failed -gt 0 -or $CommitStatus.state -in @("failure", "error")) {
    return "Fix failing GitHub checks or commit statuses before merge."
  }

  if ($ChecksSummary.pending -gt 0 -or $CommitStatus.state -eq "pending") {
    return "Wait for GitHub checks to finish, then rerun .\\run_github_pr_status.ps1."
  }

  if ($Pr -and $Pr.draft) {
    return "PR is still draft. Mark it ready for review when the branch is ready to merge."
  }

  return "PR is merge-ready from the current API perspective; continue with normal review and merge flow."
}

function Convert-ReportToMarkdown {
  param($Payload)

  $lines = @(
    "# VO3LK3R GitHub PR Status",
    "",
    "- checked_at_utc: $($Payload.checked_at_utc)",
    "- status: $($Payload.status)",
    "- branch: $($Payload.branch)",
    "- owner_repo: $($Payload.owner)/$($Payload.repo)",
    "- release_gate_status: $($Payload.release_gate_status)",
    "- next_action: $($Payload.next_action)",
    ""
  )

  if ($Payload.pr.exists) {
    $lines += "- pr: #$($Payload.pr.number) $($Payload.pr.url)"
    $lines += "- pr_state: $($Payload.pr.state)"
    $lines += "- draft: $($Payload.pr.draft)"
    $lines += "- mergeable: $($Payload.pr.mergeable)"
    $lines += "- mergeable_state: $($Payload.pr.mergeable_state)"
  } else {
    $lines += "- pr: not found"
  }

  $lines += ""
  $lines += "| check | status | http | message |"
  $lines += "|---|---|---:|---|"
  foreach ($check in $Payload.api_checks) {
    $lines += "| $($check.name) | $($check.status) | $($check.http_status) | $($check.message) |"
  }

  $lines += ""
  $lines += "## Reviews"
  $lines += ""
  $lines += "- approved: $($Payload.reviews.approved)"
  $lines += "- changes_requested: $($Payload.reviews.changes_requested)"
  $lines += "- commented: $($Payload.reviews.commented)"

  $lines += ""
  $lines += "## Checks"
  $lines += ""
  $lines += "- commit_state: $($Payload.commit_status.state)"
  $lines += "- check_runs_total: $($Payload.check_runs.total)"
  $lines += "- check_runs_success: $($Payload.check_runs.success)"
  $lines += "- check_runs_pending: $($Payload.check_runs.pending)"
  $lines += "- check_runs_failed: $($Payload.check_runs.failed)"

  return ($lines -join "`n")
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$latestPath = Join-Path $dataRoot "github_pr_status_latest.json"
$reportMdPath = Join-Path $dataRoot "github_pr_status_report.md"
$prepLatestPath = Join-Path $dataRoot "github_pr_latest.json"
$releaseGatePath = Join-Path $dataRoot "release_gate_latest.json"

$prPrep = Read-JsonFile -Path $prepLatestPath
$releaseGate = Read-JsonFile -Path $releaseGatePath
$releaseGateStatus = if ($releaseGate) { [string]$releaseGate.status } else { "unknown" }

$branchRes = Invoke-Git -Args @("branch", "--show-current")
$remoteRes = Invoke-Git -Args @("remote", "get-url", "origin")
$shaRes = Invoke-Git -Args @("rev-parse", "HEAD")
$apiChecks = New-Object System.Collections.Generic.List[object]

$branch = if ($branchRes.success) { ($branchRes.output -join "").Trim() } else { "" }
$remoteUrl = if ($remoteRes.success) { ($remoteRes.output -join "").Trim() } else { "" }
$headSha = if ($shaRes.success) { ($shaRes.output -join "").Trim() } else { "" }
$repoInfo = Convert-RemoteUrlToRepoInfo -RemoteUrl $remoteUrl

if ([string]::IsNullOrWhiteSpace($branch)) {
  $apiChecks.Add((New-ApiCheck -Name "git_branch" -Status "BLOCK" -Message "Current branch could not be determined.")) | Out-Null
} else {
  $apiChecks.Add((New-ApiCheck -Name "git_branch" -Status "PASS" -Message "Current branch resolved.")) | Out-Null
}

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
$prLookupApi = $null
$prApi = $null
$reviewsApi = $null
$checksApi = $null
$commitStatusApi = $null
$pr = $null
$reviews = @()
$checkRuns = @()
$commitStatuses = $null
$prNumberResolved = $PrNumber

if (@($apiChecks | Where-Object { $_.status -eq "BLOCK" }).Count -eq 0) {
  $repoApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)" -Token $token
  if ($repoApi.ok) {
    $apiChecks.Add((New-ApiCheck -Name "repo_api" -Status "PASS" -Message "GitHub repo API reachable." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)" -HttpStatus $repoApi.status_code)) | Out-Null
  } else {
    $apiChecks.Add((New-ApiCheck -Name "repo_api" -Status "BLOCK" -Message $repoApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)" -HttpStatus $repoApi.status_code)) | Out-Null
  }
}

if ($repoApi -and $repoApi.ok -and $prNumberResolved -le 0 -and $prPrep -and $prPrep.existing_pr -and $prPrep.existing_pr.exists) {
  $prNumberResolved = [int]$prPrep.existing_pr.number
}

if ($repoApi -and $repoApi.ok -and $prNumberResolved -le 0 -and -not [string]::IsNullOrWhiteSpace($branch)) {
  $headSpec = [uri]::EscapeDataString("$($repoInfo.owner):$branch")
  $prLookupApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls?state=open&head=$headSpec" -Token $token
  if ($prLookupApi.ok) {
    $apiChecks.Add((New-ApiCheck -Name "pulls_lookup_api" -Status "PASS" -Message "Open PR lookup by branch succeeded." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls?state=open&head=$headSpec" -HttpStatus $prLookupApi.status_code)) | Out-Null
    $pulls = @($prLookupApi.content)
    if (@($pulls).Count -gt 0) {
      $pr = $pulls[0]
      $prNumberResolved = [int]$pr.number
    }
  } else {
    $apiChecks.Add((New-ApiCheck -Name "pulls_lookup_api" -Status "BLOCK" -Message $prLookupApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls?state=open&head=$headSpec" -HttpStatus $prLookupApi.status_code)) | Out-Null
  }
}

if ($repoApi -and $repoApi.ok -and $prNumberResolved -gt 0) {
  $prApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls/$prNumberResolved" -Token $token
  if ($prApi.ok) {
    $apiChecks.Add((New-ApiCheck -Name "pull_request_api" -Status "PASS" -Message "Pull request details resolved." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls/$prNumberResolved" -HttpStatus $prApi.status_code)) | Out-Null
    $pr = $prApi.content
  } else {
    $apiChecks.Add((New-ApiCheck -Name "pull_request_api" -Status "BLOCK" -Message $prApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls/$prNumberResolved" -HttpStatus $prApi.status_code)) | Out-Null
  }
}

if (-not $pr -and $repoApi -and $repoApi.ok) {
  $apiChecks.Add((New-ApiCheck -Name "pull_request_api" -Status "WARN" -Message "No open PR could be resolved for the current branch.")) | Out-Null
}

if ($pr) {
  $reviewsApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls/$($pr.number)/reviews" -Token $token
  if ($reviewsApi.ok) {
    $apiChecks.Add((New-ApiCheck -Name "reviews_api" -Status "PASS" -Message "PR reviews resolved." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls/$($pr.number)/reviews" -HttpStatus $reviewsApi.status_code)) | Out-Null
    $reviews = @($reviewsApi.content)
  } else {
    $apiChecks.Add((New-ApiCheck -Name "reviews_api" -Status "BLOCK" -Message $reviewsApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/pulls/$($pr.number)/reviews" -HttpStatus $reviewsApi.status_code)) | Out-Null
  }

  if (-not [string]::IsNullOrWhiteSpace($headSha)) {
    $checksApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/commits/$headSha/check-runs" -Token $token
    if ($checksApi.ok) {
      $apiChecks.Add((New-ApiCheck -Name "check_runs_api" -Status "PASS" -Message "Check runs resolved." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/commits/$headSha/check-runs" -HttpStatus $checksApi.status_code)) | Out-Null
      $checkRuns = @($checksApi.content.check_runs)
    } else {
      $apiChecks.Add((New-ApiCheck -Name "check_runs_api" -Status "BLOCK" -Message $checksApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/commits/$headSha/check-runs" -HttpStatus $checksApi.status_code)) | Out-Null
    }

    $commitStatusApi = Invoke-GitHubApi -Method "GET" -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/commits/$headSha/status" -Token $token
    if ($commitStatusApi.ok) {
      $apiChecks.Add((New-ApiCheck -Name "commit_status_api" -Status "PASS" -Message "Commit status resolved." -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/commits/$headSha/status" -HttpStatus $commitStatusApi.status_code)) | Out-Null
      $commitStatuses = $commitStatusApi.content
    } else {
      $apiChecks.Add((New-ApiCheck -Name "commit_status_api" -Status "BLOCK" -Message $commitStatusApi.error -Path "/repos/$($repoInfo.owner)/$($repoInfo.repo)/commits/$headSha/status" -HttpStatus $commitStatusApi.status_code)) | Out-Null
    }
  }
}

$reviewSummary = Get-ReviewSummary -Reviews $reviews
$checksSummary = Get-ChecksRollup -CheckRuns $checkRuns
$commitState = Get-CommitStateRollup -Statuses $commitStatuses
$overallStatus = Get-OverallStatus -ApiChecks $apiChecks -Pr $pr -ReviewSummary $reviewSummary -ChecksSummary $checksSummary -CommitStatus $commitState -ReleaseGateStatus $releaseGateStatus
$checkedAtUtc = (Get-Date).ToUniversalTime().ToString("o")

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  checked_at_utc = $checkedAtUtc
  status = $overallStatus
  remote_url = $remoteUrl
  owner = if ($repoInfo) { $repoInfo.owner } else { $null }
  repo = if ($repoInfo) { $repoInfo.repo } else { $null }
  branch = $branch
  head_sha = $headSha
  token_source = [string]$tokenInfo.source
  release_gate_status = $releaseGateStatus
  pr = [pscustomobject]@{
    exists = [bool]$pr
    number = if ($pr) { [int]$pr.number } else { $null }
    url = if ($pr) { [string]$pr.html_url } else { $null }
    title = if ($pr) { [string]$pr.title } else { $null }
    state = if ($pr) { [string]$pr.state } else { $null }
    draft = if ($pr) { [bool]$pr.draft } else { $false }
    mergeable = if ($pr) { $pr.mergeable } else { $null }
    mergeable_state = if ($pr) { [string]$pr.mergeable_state } else { $null }
  }
  reviews = $reviewSummary
  check_runs = $checksSummary
  commit_status = $commitState
  api_checks = $apiChecks
  next_action = Get-NextAction -OverallStatus $overallStatus -Pr $pr -ReviewSummary $reviewSummary -ChecksSummary $checksSummary -CommitStatus $commitState -ReleaseGateStatus $releaseGateStatus
}

Write-JsonFile -Path $latestPath -Payload $payload -Depth 20
Set-Content -LiteralPath $reportMdPath -Encoding UTF8 -Value (Convert-ReportToMarkdown -Payload $payload)

$payload | ConvertTo-Json -Depth 20
if ($overallStatus -eq "BLOCK") { exit 2 }
if ($overallStatus -eq "WARN") { exit 1 }
exit 0
