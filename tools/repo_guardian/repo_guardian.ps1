[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('preflight', 'staged')]
    [string]$Mode
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSVersion.Major -ge 7) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$OutDir = Join-Path $ScriptRoot 'out'
$GeneratedAt = Get-Date

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$BlockedFindings = New-Object System.Collections.Generic.List[object]
$Warnings = New-Object System.Collections.Generic.List[object]
$Info = New-Object System.Collections.Generic.List[object]

function Add-Finding {
    param(
        [string]$Severity,
        [string]$Rule,
        [string]$Path,
        [string]$Message
    )

    $entry = [PSCustomObject]@{
        severity = $Severity
        rule     = $Rule
        path     = $Path
        message  = $Message
    }

    if ($Severity -eq 'blocked') {
        $script:BlockedFindings.Add($entry) | Out-Null
    }
    elseif ($Severity -eq 'warning') {
        $script:Warnings.Add($entry) | Out-Null
    }
    else {
        $script:Info.Add($entry) | Out-Null
    }
}

function Invoke-Git {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Args
    )

    $oldEap = $ErrorActionPreference
    $raw = @()
    $exitCode = 1
    try {
        $ErrorActionPreference = 'Continue'
        $raw = & git @Args 2>&1
        $exitCode = $LASTEXITCODE
    }
    catch {
        $raw = @($_.Exception.Message)
        if ($LASTEXITCODE -ne $null -and $LASTEXITCODE -ne 0) {
            $exitCode = $LASTEXITCODE
        }
    }
    finally {
        $ErrorActionPreference = $oldEap
    }

    $outputText = ($raw | ForEach-Object { $_.ToString() }) -join "`n"

    return [PSCustomObject]@{
        Success  = ($exitCode -eq 0)
        ExitCode = $exitCode
        Output   = $outputText
    }
}

function Convert-FromNullTerminated {
    param([string]$Text)

    if ([string]::IsNullOrEmpty($Text)) {
        return @()
    }

    $parts = $Text -split "`0"
    return @($parts | Where-Object { $_ -ne '' })
}

$gitCheck = Invoke-Git -Args @('rev-parse', '--is-inside-work-tree')
$insideRepo = $gitCheck.Success -and ($gitCheck.Output.Trim() -eq 'true')

$workspaceSummary = [PSCustomObject]@{
    staged    = 0
    unstaged  = 0
    untracked = 0
    clean     = $false
}

$stagedFiles = @()
$stagedAddedFiles = @()

if (-not $insideRepo) {
    Add-Finding -Severity 'blocked' -Rule 'git_repo_missing' -Path '.' -Message 'Kein Git-Repository erkannt. Repo-Guardian kann staged Aenderungen nicht sicher pruefen.'
}
else {
    $statusRes = Invoke-Git -Args @('status', '--porcelain=v1', '--untracked-files=all')
    if (-not $statusRes.Success) {
        Add-Finding -Severity 'blocked' -Rule 'git_status_failed' -Path '.' -Message 'git status konnte nicht gelesen werden.'
    }
    else {
        $statusLines = @($statusRes.Output -split "`r?`n" | Where-Object { $_ -ne '' })
        foreach ($line in $statusLines) {
            if ($line.Length -lt 3) { continue }
            $x = $line.Substring(0, 1)
            $y = $line.Substring(1, 1)

            if ($x -ne ' ' -and $x -ne '?') { $workspaceSummary.staged++ }
            if ($y -ne ' ') { $workspaceSummary.unstaged++ }
            if ($x -eq '?' -and $y -eq '?') { $workspaceSummary.untracked++ }
        }

        $workspaceSummary.clean = (($workspaceSummary.staged + $workspaceSummary.unstaged + $workspaceSummary.untracked) -eq 0)
    }

    $stagedNameRes = Invoke-Git -Args @('diff', '--cached', '--name-only', '-z')
    if (-not $stagedNameRes.Success) {
        Add-Finding -Severity 'blocked' -Rule 'git_staged_list_failed' -Path '.' -Message 'Staged Dateiliste konnte nicht gelesen werden.'
    }
    else {
        $stagedFiles = @(Convert-FromNullTerminated -Text $stagedNameRes.Output)
    }

    $addedRes = Invoke-Git -Args @('diff', '--cached', '--diff-filter=A', '--name-only', '-z')
    if ($addedRes.Success) {
        $stagedAddedFiles = @(Convert-FromNullTerminated -Text $addedRes.Output)
    }
}

$blockedPathRules = @(
    [PSCustomObject]@{ Name = 'blocked_env_file'; Regex = '(^|/|\\)\.env(\..*)?$' },
    [PSCustomObject]@{ Name = 'blocked_private_key_file'; Regex = '\.pem$|(^|/|\\)id_rsa(\..*)?$' },
    [PSCustomObject]@{ Name = 'blocked_token_dump'; Regex = 'token(s)?([._-]?dump)?(\.(txt|json|log))?$' },
    [PSCustomObject]@{ Name = 'blocked_key_inventory'; Regex = 'key[_-]?inventory' }
)

foreach ($path in $stagedFiles) {
    foreach ($rule in $blockedPathRules) {
        if ($path -match $rule.Regex) {
            Add-Finding -Severity 'blocked' -Rule $rule.Name -Path $path -Message 'Sensible Datei ist staged und wird blockiert.'
            break
        }
    }
}

$secretRules = @(
    [PSCustomObject]@{ Name = 'secret_aws_access_key'; Regex = 'AKIA[0-9A-Z]{16}' },
    [PSCustomObject]@{ Name = 'secret_github_token'; Regex = 'gh[pousr]_[A-Za-z0-9_]{20,}' },
    [PSCustomObject]@{ Name = 'secret_slack_token'; Regex = 'xox[baprs]-[A-Za-z0-9-]{10,}' },
    [PSCustomObject]@{ Name = 'secret_private_key_material'; Regex = '-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----' },
    [PSCustomObject]@{ Name = 'secret_jwt_like'; Regex = 'eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}' },
    [PSCustomObject]@{ Name = 'secret_assignment_generic'; Regex = '(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*[A-Za-z0-9_\-\/\+=]{12,}' }
)

$reportedSecretHits = @{}

if ($insideRepo -and $stagedFiles.Count -gt 0) {
    $diffRes = Invoke-Git -Args @('diff', '--cached', '--patch', '--no-color', '--unified=0')
    if (-not $diffRes.Success) {
        Add-Finding -Severity 'blocked' -Rule 'git_staged_diff_failed' -Path '.' -Message 'Staged Diff konnte nicht gelesen werden.'
    }
    else {
        $currentFile = ''
        $lines = $diffRes.Output -split "`r?`n"

        foreach ($line in $lines) {
            if ($line.StartsWith('+++ b/')) {
                $currentFile = $line.Substring(6)
                continue
            }
            if ($line.StartsWith('+++ /dev/null')) {
                $currentFile = ''
                continue
            }
            if ($line.StartsWith('+') -and -not $line.StartsWith('+++')) {
                $addedLine = $line.Substring(1)
                foreach ($rule in $secretRules) {
                    if ($addedLine -match $rule.Regex) {
                        $hitKey = "$currentFile|$($rule.Name)"
                        if (-not $reportedSecretHits.ContainsKey($hitKey)) {
                            $reportedSecretHits[$hitKey] = $true
                            Add-Finding -Severity 'blocked' -Rule $rule.Name -Path $currentFile -Message 'Secret-Muster in staged Diff erkannt (Wert wird nicht ausgegeben).'
                        }
                    }
                }
            }
        }
    }
}

$maxBytes = 25MB
foreach ($path in $stagedAddedFiles | Select-Object -Unique) {
    $sizeRes = Invoke-Git -Args @('cat-file', '-s', ":$path")
    if ($sizeRes.Success) {
        [int64]$size = 0
        if ([int64]::TryParse($sizeRes.Output.Trim(), [ref]$size)) {
            if ($size -gt $maxBytes) {
                $sizeMb = [math]::Round($size / 1MB, 2)
                Add-Finding -Severity 'warning' -Rule 'large_new_file' -Path $path -Message "Neu gestagte Datei ist gross (${sizeMb} MB > 25 MB)."
            }
        }
    }
}

if ($Mode -eq 'preflight' -and $insideRepo) {
    if (-not $workspaceSummary.clean) {
        Add-Finding -Severity 'warning' -Rule 'workspace_not_clean' -Path '.' -Message 'Workspace ist nicht sauber (staged/unstaged/untracked vorhanden).'
    }
}

$exitCode = 0
if ($BlockedFindings.Count -gt 0) {
    $exitCode = 2
}
elseif ($Warnings.Count -gt 0) {
    $exitCode = 1
}

$report = [PSCustomObject]@{
    mode = $Mode
    generated_at = $GeneratedAt.ToString('o')
    timezone = [System.TimeZoneInfo]::Local.Id
    repo_detected = $insideRepo
    workspace = $workspaceSummary
    staged_file_count = $stagedFiles.Count
    blocked = $BlockedFindings.ToArray()
    warnings = $Warnings.ToArray()
    info = $Info.ToArray()
    exit_code = $exitCode
}

$jsonPath = Join-Path $OutDir ("repo_guardian_{0}_latest.json" -f $Mode)
$textPath = Join-Path $OutDir ("repo_guardian_{0}_latest.txt" -f $Mode)

$report | ConvertTo-Json -Depth 6 | Set-Content -Path $jsonPath -Encoding UTF8

$textLines = New-Object System.Collections.Generic.List[string]
$textLines.Add("Repo-Guardian Report ($Mode)") | Out-Null
$textLines.Add("Generated at: $($report.generated_at)") | Out-Null
$textLines.Add("Timezone: $($report.timezone)") | Out-Null
$textLines.Add("Repo detected: $($report.repo_detected)") | Out-Null
$textLines.Add("Workspace staged/unstaged/untracked: $($workspaceSummary.staged)/$($workspaceSummary.unstaged)/$($workspaceSummary.untracked)") | Out-Null
$textLines.Add("Staged files: $($stagedFiles.Count)") | Out-Null
$textLines.Add("") | Out-Null

if ($BlockedFindings.Count -gt 0) {
    $textLines.Add('Blocked findings:') | Out-Null
    foreach ($f in $BlockedFindings) {
        $textLines.Add("- [$($f.rule)] $($f.path)") | Out-Null
    }
}

if ($Warnings.Count -gt 0) {
    if ($BlockedFindings.Count -gt 0) { $textLines.Add('') | Out-Null }
    $textLines.Add('Warnings:') | Out-Null
    foreach ($f in $Warnings) {
        $textLines.Add("- [$($f.rule)] $($f.path)") | Out-Null
    }
}

if ($BlockedFindings.Count -eq 0 -and $Warnings.Count -eq 0) {
    $textLines.Add('No blocked findings or warnings.') | Out-Null
}

$textLines.Add('') | Out-Null
$textLines.Add("Exit code: $exitCode") | Out-Null

Set-Content -Path $textPath -Value $textLines -Encoding UTF8

Write-Host "Repo-Guardian mode=$Mode exit_code=$exitCode"
Write-Host "Report: $textPath"
Write-Host "Report JSON: $jsonPath"

exit $exitCode
