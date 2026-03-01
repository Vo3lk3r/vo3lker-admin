param(
    [ValidateSet("minimal", "full")]
    [string]$Mode = "minimal",
    [string]$ApprovalToken = "",
    [string]$ApprovalFile = "reports/stability_core/CODEX_APPROVAL_TOKEN.txt",
    [switch]$WaitForApproval,
    [int]$ApprovalTimeoutSeconds = 900,
    [int]$PollSeconds = 5
)

$ErrorActionPreference = "Stop"

function Write-Info([string]$msg) { Write-Host "[INFO] $msg" }
function Write-Warn([string]$msg) { Write-Host "[WARN] $msg" }
function Write-Err([string]$msg) { Write-Host "[ERROR] $msg" }

function Resolve-RepoRoot {
    $root = (& git rev-parse --show-toplevel 2>$null).Trim()
    if (-not $root) {
        throw "Kein Git-Repository erkannt."
    }
    return $root
}

function Run-BatAndCheck {
    param(
        [string]$Path,
        [string]$Name
    )
    Write-Info "Run: $Name"
    & $Path
    if ($LASTEXITCODE -ne 0) {
        throw "$Name fehlgeschlagen (ExitCode=$LASTEXITCODE)."
    }
}

function Get-ApprovalValue {
    param([string]$DirectToken, [string]$FilePath)
    if ($DirectToken) { return $DirectToken.Trim() }
    if (Test-Path -LiteralPath $FilePath) {
        return (Get-Content -LiteralPath $FilePath -Raw).Trim()
    }
    return ""
}

function New-PreviewReport {
    param(
        [string]$RepoRoot,
        [string]$OutPath
    )
    $status = & git status --short
    $modified = ($status | Where-Object { $_ -match '^\s*M ' }).Count
    $untracked = ($status | Where-Object { $_ -match '^\?\? ' }).Count

    $lines = @()
    $lines += "# TASK_LIST_PREVIEW"
    $lines += ""
    $lines += "- Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    $lines += "- Repo: $RepoRoot"
    $lines += "- Modified: $modified"
    $lines += "- Untracked: $untracked"
    $lines += ""
    $lines += "## Prioritaeten"
    $lines += "- P0: Stability Gate PASS halten"
    $lines += "- P1: Scope-Lock auf konkrete Dateien"
    $lines += "- P2: Report/Audit aktualisieren"
    $lines += ""
    $lines += "## Risiko-Zonen"
    $lines += "- R1: nur lokal/read-only"
    $lines += "- R2: lokale File-Edits"
    $lines += "- R3: git write (commit/push)"
    $lines += "- R4: extern/oeffentlich"
    $lines += ""
    $lines += "## SCOPE LOCK"
    $lines += "- Zulassige Dateien: vor Execute explizit festlegen."
    $lines += ""
    $lines += "## DoD"
    $lines += "- Stability PASS"
    $lines += "- Reports geschrieben (Repo authoritative)"
    $lines += "- Added/Changed/Fixed/Risks/Next dokumentiert"
    $lines += ""
    $lines += "WAITING FOR APPROVAL: EXECUTE"
    $lines += "Freigabe-Befehl: APPROVED: EXECUTE"

    New-Item -ItemType Directory -Path (Split-Path $OutPath) -Force | Out-Null
    Set-Content -Path $OutPath -Value $lines -Encoding UTF8
}

function New-ExecutionReport {
    param(
        [string]$OutPath,
        [string]$Mode
    )
    $lines = @()
    $lines += "# CODEX_SESSION_RUNNER_DONE"
    $lines += ""
    $lines += "- Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    $lines += "- Mode: $Mode"
    $lines += ""
    $lines += "Added:"
    $lines += "- Session runner executed."
    $lines += "Changed:"
    $lines += "- Stability checks and preview flow completed."
    $lines += "Fixed:"
    $lines += "- None"
    $lines += "Risks:"
    $lines += "- None"
    $lines += "Next:"
    $lines += "- Continue with scoped EXECUTE changes."

    New-Item -ItemType Directory -Path (Split-Path $OutPath) -Force | Out-Null
    Set-Content -Path $OutPath -Value $lines -Encoding UTF8
}

$repoRoot = Resolve-RepoRoot
Set-Location $repoRoot

$stabilityBat = Join-Path $repoRoot "tools\stability_core\run\STABILITY_CHECK_SILENT.bat"
$statusBat = Join-Path $repoRoot "tools\stability_core\run\AUTOSTART_STATUS.bat"
$cleanupBat = Join-Path $repoRoot "tools\stability_core\run\REPORT_CLEANUP.bat"
$mirrorBat = Join-Path $repoRoot "tools\stability_core\run\COPY_REPORTS_TO_DESKTOP_ON_DEMAND.bat"

$previewPath = Join-Path $repoRoot ("reports/stability_core/TASK_LIST_PREVIEW_{0}.md" -f (Get-Date -Format "yyyy-MM-dd_HH-mm-ss"))
$donePath = Join-Path $repoRoot "reports/stability_core/CODEX_SESSION_RUNNER_DONE.md"

try {
    Run-BatAndCheck -Path $stabilityBat -Name "STABILITY_CHECK_SILENT"
    Write-Info "Run: AUTOSTART_STATUS (read-only)"
    & $statusBat

    New-PreviewReport -RepoRoot $repoRoot -OutPath $previewPath
    Write-Info "Preview report: $previewPath"

    $approval = Get-ApprovalValue -DirectToken $ApprovalToken -FilePath $ApprovalFile
    if ($approval -ne "APPROVED: EXECUTE" -and -not $WaitForApproval) {
        Write-Warn "WAITING FOR APPROVAL: EXECUTE"
        Write-Warn "Freigabe-Befehl: APPROVED: EXECUTE"
        exit 20
    }

    if ($approval -ne "APPROVED: EXECUTE" -and $WaitForApproval) {
        $deadline = (Get-Date).AddSeconds($ApprovalTimeoutSeconds)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Seconds $PollSeconds
            $approval = Get-ApprovalValue -DirectToken $ApprovalToken -FilePath $ApprovalFile
            if ($approval -eq "APPROVED: EXECUTE") { break }
        }
    }

    if ($approval -ne "APPROVED: EXECUTE") {
        Write-Warn "Approval timeout. Token nicht erhalten."
        exit 21
    }

    Write-Info "APPROVED: EXECUTE erkannt."
    if ($Mode -eq "full") {
        if (Test-Path -LiteralPath $cleanupBat) {
            Write-Info "Run: REPORT_CLEANUP"
            & $cleanupBat
        }
        if (Test-Path -LiteralPath $mirrorBat) {
            Write-Info "Run: COPY_REPORTS_TO_DESKTOP_ON_DEMAND (best effort)"
            & $mirrorBat
        }
    }

    Run-BatAndCheck -Path $stabilityBat -Name "STABILITY_CHECK_SILENT (validate)"
    New-ExecutionReport -OutPath $donePath -Mode $Mode
    Write-Info "Done report: $donePath"
    exit 0
}
catch {
    Write-Err $_.Exception.Message
    exit 1
}
