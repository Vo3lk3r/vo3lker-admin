<#
Vo3lk3r Doctor — Startup Full Check
- Scans roots for git repos (bounded depth)
- Checks git status, remotes, branch/upstream, ahead/behind, last commit
- Runs best-effort tests depending on repo type
- Writes report bundle: report.md, report.json, report.html
#>

[CmdletBinding()]
param(
  [string[]]$Roots = @(
    (Join-Path $env:USERPROFILE "Vo3lk3r"),
    (Join-Path $env:USERPROFILE "codex_work")
  ),
  [int]$MaxDepth = 6,
  [switch]$AutoPush = $false,
  [switch]$OpenReport = $false
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"

function New-Dir([string]$p) { if (!(Test-Path $p)) { New-Item -ItemType Directory -Force -Path $p | Out-Null } }

function Exec-Capture {
  param(
    [Parameter(Mandatory = $true)][string]$FilePath,
    [string[]]$Args = @(),
    [string]$WorkingDirectory = $PWD.Path
  )
  # Ensure working directory exists; fallback to current
  if (-not $WorkingDirectory -or -not (Test-Path -LiteralPath $WorkingDirectory)) {
    $WorkingDirectory = $PWD.Path
  }

  # Resolve command availability early
  $cmd = Get-Command $FilePath -ErrorAction SilentlyContinue
  if (-not $cmd) {
    return [pscustomobject]@{ ExitCode = 127; StdOut = ""; StdErr = "Command not found: $FilePath" }
  }

  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $FilePath
  $psi.WorkingDirectory = $WorkingDirectory
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError = $true
  $psi.UseShellExecute = $false
  $psi.CreateNoWindow = $true
  if ($Args -and $Args.Count -gt 0) {
    foreach ($a in $Args) { [void]$psi.ArgumentList.Add($a) }
  }

  $stdout = ""
  $stderr = ""
  $exit = 0
  try {
    $p = New-Object System.Diagnostics.Process
    $p.StartInfo = $psi
    [void]$p.Start()
    $stdout = $p.StandardOutput.ReadToEnd()
    $stderr = $p.StandardError.ReadToEnd()
    $p.WaitForExit()
    $exit = $p.ExitCode
  }
  catch {
    $stdout = ""
    $stderr = $_.Exception.Message
    $exit = 127
  }

  return [pscustomobject]@{
    ExitCode = $exit
    StdOut   = $stdout.TrimEnd()
    StdErr   = $stderr.TrimEnd()
  }
}

function Has-Cmd([string]$name) {
  return $null -ne (Get-Command $name -ErrorAction SilentlyContinue)
}

function Find-GitRepos {
  param([string]$root, [int]$maxDepth)

  $repos = New-Object System.Collections.Generic.List[string]
  if (!(Test-Path $root)) { return $repos }

  $queue = New-Object System.Collections.Generic.Queue[object]
  $queue.Enqueue(@($root, 0))

  while ($queue.Count -gt 0) {
    $item = $queue.Dequeue()
    $path = $item[0]
    $d = [int]$item[1]

    # repo root?
    if (Test-Path (Join-Path $path ".git")) {
      $repos.Add($path) | Out-Null
      continue
    }

    if ($d -ge $maxDepth) { continue }

    try {
      Get-ChildItem -LiteralPath $path -Directory -Force -ErrorAction SilentlyContinue | ForEach-Object {
        $queue.Enqueue(@($_.FullName, $d + 1))
      }
    }
    catch { }
  }

  return $repos
}

# Output folder
$ts = Get-Date -Format "yyyy-MM-dd_HHmmss"
$outRoot = Join-Path $env:USERPROFILE "Vo3lk3r_Doctor\out\$ts"
New-Dir $outRoot

# System snapshot
$sys = [ordered]@{}
$sys.TimestampLocal = (Get-Date).ToString("o")
$sys.ComputerName = $env:COMPUTERNAME
$sys.UserName = $env:USERNAME
$sys.PSVersion = $PSVersionTable.PSVersion.ToString()

$sys.Tools = [ordered]@{
  git    = (Has-Cmd "git")
  python = (Has-Cmd "python")
  node   = (Has-Cmd "node")
  npm    = (Has-Cmd "npm")
  dotnet = (Has-Cmd "dotnet")
  docker = (Has-Cmd "docker")
  gh     = (Has-Cmd "gh")
}

# Network quick checks
$net = [ordered]@{}
try { $net.GitHubPing = (Test-Connection github.com -Count 1 -Quiet) } catch { $net.GitHubPing = $false }
try { $net.DNS_github = ([System.Net.Dns]::GetHostAddresses("github.com").Count -gt 0) } catch { $net.DNS_github = $false }

# Identify GitHub login (if gh is present and authenticated)
$ghLogin = $null
if ($sys.Tools.gh) {
  $r = Exec-Capture -FilePath "gh" -Args @("auth", "status") -WorkingDirectory $PWD.Path
  if ($r.ExitCode -eq 0) {
    $r2 = Exec-Capture -FilePath "gh" -Args @("api", "user", "--jq", ".login") -WorkingDirectory $PWD.Path
    if ($r2.ExitCode -eq 0 -and $r2.StdOut) { $ghLogin = $r2.StdOut.Trim() }
  }
}

# Discover repos
$allRepos = New-Object System.Collections.Generic.List[string]
foreach ($root in $Roots) {
  $found = Find-GitRepos -root $root -maxDepth $MaxDepth
  foreach ($p in $found) { $allRepos.Add($p) | Out-Null }
}
$allRepos = $allRepos | Sort-Object -Unique

$repoResults = @()

function Git([string]$repo, [string[]]$args) {
  return Exec-Capture -FilePath "git" -Args $args -WorkingDirectory $repo
}

function Detect-RepoType([string]$repo) {
  $types = @()
  if ((Test-Path (Join-Path $repo "pyproject.toml")) -or (Test-Path (Join-Path $repo "requirements.txt"))) { $types += "python" }
  if (Test-Path (Join-Path $repo "package.json")) { $types += "node" }
  if (Get-ChildItem -LiteralPath $repo -Filter "*.sln" -File -ErrorAction SilentlyContinue | Select-Object -First 1) { $types += "dotnet" }
  if ((Test-Path (Join-Path $repo "docker-compose.yml")) -or (Test-Path (Join-Path $repo "compose.yml"))) { $types += "docker" }
  if ($types.Count -eq 0) { $types += "unknown" }
  return $types -join ","
}

foreach ($repo in $allRepos) {
  $rr = [ordered]@{
    path     = $repo
    name     = (Split-Path $repo -Leaf)
    repoType = Detect-RepoType $repo
    git      = [pscustomobject]@{
      status      = ""
      remotes     = ""
      branch      = ""
      head        = ""
      lastCommit  = ""
      upstream    = ""
      behind      = $null
      ahead       = $null
      githubOwner = ""
      githubRepo  = ""
    }
    tests    = @()
    warnings = @()
    errors   = @()
  }

  if (-not $sys.Tools.git) {
    $rr.errors += "git not found in PATH"
    $repoResults += [pscustomobject]$rr
    continue
  }

  # Basic git info
  $rr.git.status = (Git $repo @("status", "-sb")).StdOut
  $rr.git.remotes = (Git $repo @("remote", "-v")).StdOut
  $rr.git.branch = (Git $repo @("rev-parse", "--abbrev-ref", "HEAD")).StdOut
  $rr.git.head = (Git $repo @("rev-parse", "HEAD")).StdOut
  $rr.git.lastCommit = (Git $repo @("log", "-1", "--oneline", "--decorate")).StdOut

  # Upstream + ahead/behind
  $up = Git $repo @("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
  if ($up.ExitCode -eq 0 -and $up.StdOut) {
    $rr.git.upstream = $up.StdOut.Trim()
    $ab = Git $repo @("rev-list", "--left-right", "--count", "@{u}...HEAD")
    if ($ab.ExitCode -eq 0 -and $ab.StdOut) {
      $parts = $ab.StdOut.Trim().Split(" ", [System.StringSplitOptions]::RemoveEmptyEntries)
      if ($parts.Count -ge 2) {
        $rr.git.behind = [int]$parts[0]
        $rr.git.ahead = [int]$parts[1]
      }
    }
  }
  else {
    $rr.warnings += "No upstream configured for current branch (cannot compute ahead/behind)."
  }

  # Common GitHub profile causes
  if ($rr.git.branch -and ($rr.git.branch -notin @("main", "master"))) {
    $rr.warnings += "Working on non-default branch '$($rr.git.branch)'. Contributions may not count until merged into default branch."
  }

  # Remote sanity: parse origin
  if ($rr.git.remotes -match "origin") {
    if ($rr.git.remotes -match "github\.com[:/](?<owner>[^/]+)/(?<repo>[^ \n\r]+)") {
      $owner = $Matches["owner"]
      $repoName = $Matches["repo"] -replace "\.git$", ""
      $rr.git.githubOwner = $owner
      $rr.git.githubRepo = $repoName
      if ($ghLogin -and $owner -and ($owner -ne $ghLogin)) {
        $rr.warnings += "Origin owner '$owner' differs from gh login '$ghLogin' (possible wrong account/remote)."
      }
    }
  }

  # Optional autopush
  if ($AutoPush -and ($rr.git.ahead -gt 0)) {
    $push = Git $repo @("push")
    if ($push.ExitCode -ne 0) { $rr.errors += "AutoPush failed: $($push.StdErr)" }
    else { $rr.tests += [ordered]@{ name = "git push"; ok = $true; details = $push.StdOut } }
  }

  # Repo tests (best effort)
  # Python
  if ($rr.repoType -match "python" -and $sys.Tools.python) {
    $t = Exec-Capture -FilePath "python" -Args @("-m", "compileall", ".") -WorkingDirectory $repo
    $rr.tests += [ordered]@{ name = "python compileall"; ok = ($t.ExitCode -eq 0); details = ($t.StdOut + "`n" + $t.StdErr).Trim() }
    $pt = Exec-Capture -FilePath "python" -Args @("-m", "pytest", "-q") -WorkingDirectory $repo
    if ($pt.ExitCode -eq 0 -or $pt.StdErr -match "pytest") {
      $rr.tests += [ordered]@{ name = "pytest"; ok = ($pt.ExitCode -eq 0); details = ($pt.StdOut + "`n" + $pt.StdErr).Trim() }
    }
  }
  elseif ($rr.repoType -match "python" -and -not $sys.Tools.python) {
    $rr.warnings += "Python repo detected but python not found in PATH."
  }

  # Node
  if ($rr.repoType -match "node" -and $sys.Tools.npm) {
    $ni = Exec-Capture -FilePath "npm" -Args @("ci", "--silent") -WorkingDirectory $repo
    $rr.tests += [ordered]@{ name = "npm ci"; ok = ($ni.ExitCode -eq 0); details = ($ni.StdOut + "`n" + $ni.StdErr).Trim() }
    $nt = Exec-Capture -FilePath "npm" -Args @("test", "--silent") -WorkingDirectory $repo
    $rr.tests += [ordered]@{ name = "npm test"; ok = ($nt.ExitCode -eq 0); details = ($nt.StdOut + "`n" + $nt.StdErr).Trim() }
  }
  elseif ($rr.repoType -match "node" -and -not $sys.Tools.npm) {
    $rr.warnings += "Node repo detected but npm not found in PATH."
  }

  # .NET
  if ($rr.repoType -match "dotnet" -and $sys.Tools.dotnet) {
    $dt = Exec-Capture -FilePath "dotnet" -Args @("test", "-c", "Release") -WorkingDirectory $repo
    $rr.tests += [ordered]@{ name = "dotnet test"; ok = ($dt.ExitCode -eq 0); details = ($dt.StdOut + "`n" + $dt.StdErr).Trim() }
  }
  elseif ($rr.repoType -match "dotnet" -and -not $sys.Tools.dotnet) {
    $rr.warnings += ".NET repo detected but dotnet not found in PATH."
  }

  # Docker compose config sanity
  if ($rr.repoType -match "docker" -and $sys.Tools.docker) {
    $composeFile = $null
    if (Test-Path (Join-Path $repo "docker-compose.yml")) { $composeFile = "docker-compose.yml" }
    elseif (Test-Path (Join-Path $repo "compose.yml")) { $composeFile = "compose.yml" }

    if ($composeFile) {
      $dc = Exec-Capture -FilePath "docker" -Args @("compose", "-f", $composeFile, "config") -WorkingDirectory $repo
      $rr.tests += [ordered]@{ name = "docker compose config"; ok = ($dc.ExitCode -eq 0); details = ($dc.StdOut + "`n" + $dc.StdErr).Trim() }
    }
  }
  elseif ($rr.repoType -match "docker" -and -not $sys.Tools.docker) {
    $rr.warnings += "Docker compose detected but docker not found in PATH."
  }

  # fsck quick integrity (non-fatal)
  $fsck = Git $repo @("fsck", "--no-reflogs")
  if ($fsck.ExitCode -ne 0 -and $fsck.StdErr) {
    $rr.warnings += "git fsck warnings: $($fsck.StdErr)"
  }

  # Final: ahead>0 warn loudly
  if ($rr.git.ahead -gt 0) {
    $rr.warnings += "Repo is AHEAD of upstream by $($rr.git.ahead) commit(s): likely not pushed."
  }

  $repoResults += [pscustomobject]$rr
}

# Build report objects
$bundle = [ordered]@{
  system    = $sys
  network   = $net
  ghLogin   = $ghLogin
  roots     = $Roots
  maxDepth  = $MaxDepth
  repoCount = $repoResults.Count
  repos     = $repoResults
}

# Write JSON
$jsonPath = Join-Path $outRoot "report.json"
$bundle | ConvertTo-Json -Depth 12 | Out-File -FilePath $jsonPath -Encoding UTF8

# Write Markdown (human)
$mdPath = Join-Path $outRoot "report.md"
$lines = New-Object System.Collections.Generic.List[string]
$lines.Add("# Vo3lk3r Doctor Report") | Out-Null
$lines.Add("") | Out-Null
$lines.Add("**Timestamp:** $($sys.TimestampLocal)") | Out-Null
$lines.Add("**Computer:** $($sys.ComputerName) / **User:** $($sys.UserName)") | Out-Null
$lines.Add("**GitHub Ping:** $($net.GitHubPing) / **DNS:** $($net.DNS_github)") | Out-Null
if ($ghLogin) { $lines.Add("**gh login:** $ghLogin") | Out-Null }
$lines.Add("") | Out-Null
$lines.Add("## Summary") | Out-Null
$lines.Add("- Repos found: **$($repoResults.Count)**") | Out-Null

$issues = 0
foreach ($r in $repoResults) { $issues += ($r.errors.Count + $r.warnings.Count) }
$lines.Add("- Total findings (warnings+errors): **$issues**") | Out-Null
$lines.Add("") | Out-Null

$lines.Add("## Repo Overview") | Out-Null
foreach ($r in $repoResults) {
  $ahead = "?"
  if ($null -ne $r.git.ahead) { $ahead = $r.git.ahead }
  $behind = "?"
  if ($null -ne $r.git.behind) { $behind = $r.git.behind }
  $lines.Add("### $($r.name)") | Out-Null
  $lines.Add("- Path: $($r.path)") | Out-Null
  $lines.Add("- Type: $($r.repoType)") | Out-Null
  $lines.Add("- Branch: $($r.git.branch) | Ahead: $ahead | Behind: $behind") | Out-Null
  if ($r.git.githubOwner -and $r.git.githubRepo) {
    $lines.Add("- Remote (origin): $($r.git.githubOwner)/$($r.git.githubRepo)") | Out-Null
  }
  $lines.Add("- Last commit: $($r.git.lastCommit)") | Out-Null

  if ($r.errors.Count -gt 0) {
    $lines.Add("") | Out-Null
    $lines.Add("**ERRORS:**") | Out-Null
    foreach ($e in $r.errors) { $lines.Add("- $e") | Out-Null }
  }

  if ($r.warnings.Count -gt 0) {
    $lines.Add("") | Out-Null
    $lines.Add("**WARNINGS:**") | Out-Null
    foreach ($w in $r.warnings) { $lines.Add("- $w") | Out-Null }
  }

  if ($r.tests.Count -gt 0) {
    $lines.Add("") | Out-Null
    $lines.Add("**TESTS:**") | Out-Null
    foreach ($t in $r.tests) {
      $ok = if ($t.ok) { "OK" } else { "FAIL" }
      $lines.Add("- [$ok] $($t.name)") | Out-Null
    }
  }

  $lines.Add("") | Out-Null
}

$lines | Out-File -FilePath $mdPath -Encoding UTF8

# Write HTML (simple wrapper)
$htmlPath = Join-Path $outRoot "report.html"
$mdContent = Get-Content -LiteralPath $mdPath -Raw
$html = @"
<!doctype html>
<html><head><meta charset="utf-8">
<title>Vo3lk3r Doctor Report</title>
<style>
body{font-family:Segoe UI,Arial,sans-serif;margin:24px;}
pre{white-space:pre-wrap;word-wrap:break-word;background:#f6f8fa;padding:16px;border-radius:8px;border:1px solid #ddd;}
</style></head>
<body>
<h1>Vo3lk3r Doctor Report</h1>
<pre>$([System.Web.HttpUtility]::HtmlEncode($mdContent))</pre>
</body></html>
"@
$html | Out-File -FilePath $htmlPath -Encoding UTF8

# Optionally open report
if ($OpenReport) {
  Start-Process $htmlPath | Out-Null
}

Write-Host "Vo3lk3r Doctor finished. Output: $outRoot"
