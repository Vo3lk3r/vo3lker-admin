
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

function Mask-PathForSummary {
    param($Path)
    return $Path
}

function Invoke-ExternalOrThrow {
    param($Command, $Args)
    & $Command @Args
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $Command $Args"
    }
}

function Assert-PatchesSizeGuard {
    param($RepoRoot)
    # No-op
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

function New-RepoVenvIfMissing {
    param($RepoRoot)
    # No-op
}

Export-ModuleMember -Function *
