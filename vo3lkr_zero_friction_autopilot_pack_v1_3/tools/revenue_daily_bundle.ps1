param(
    [string]$MirrorPath = "C:\Users\volke\Desktop\Info für GPT",
    [switch]$NoMirror
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$date = Get-Date -Format "yyyy-MM-dd"
$reportRoot = Join-Path $repoRoot "reports\revenue_engine"
New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null

Write-Host "[bundle] Schritt 1/3: Morning Brief erzeugen..."
pwsh -File .\tools\revenue_morning_brief.ps1 -NoMirror | Out-Host

Write-Host "[bundle] Schritt 2/3: Evening Wrap erzeugen..."
pwsh -File .\tools\revenue_evening_wrap.ps1 -NoMirror | Out-Host

Write-Host "[bundle] Schritt 3/3: Daily Handover erzeugen..."
$morningPath = Join-Path $reportRoot ($date + "__morning_brief_de.md")
$eveningPath = Join-Path $reportRoot ($date + "__evening_wrap_de.md")
$doctorPath = Join-Path $reportRoot ($date + "__doctor_de.md")
$handoverPath = Join-Path $reportRoot ($date + "__handover_de.md")

function Get-LineValue([string]$path, [string]$prefix) {
    if (-not (Test-Path $path)) { return "n/a" }
    foreach ($line in (Get-Content $path -Encoding UTF8)) {
        $l = $line.Trim()
        if ($l.StartsWith($prefix)) {
            return $l.Substring($prefix.Length).Trim().Replace("**", "")
        }
    }
    return "n/a"
}

$decision = Get-LineValue $eveningPath "- Entscheidung:"
$risk = Get-LineValue $eveningPath "- Risiko:"
$health = Get-LineValue $doctorPath "- Health:"

$handover = @()
$handover += "# Daily Handover – Revenue Engine (DE) – $date"
$handover += "Zeit: $(Get-Date -Format 'HH:mm:ss')"
$handover += ""
$handover += "## Tagesstand"
$handover += "- Entscheidung: **$decision**"
$handover += "- Risiko: **$risk**"
$handover += "- Health: **$health**"
$handover += ""
$handover += "## Artefakte"
$handover += "- Morning Brief: $morningPath"
$handover += "- Evening Wrap: $eveningPath"
$handover += "- Doctor: $doctorPath"
$handover += ""
$handover += "## Nächste Schritte"
$handover += "1. Due Diligence und Review-Checkliste weiter schließen."
$handover += "2. Nächsten SAFE-Lauf über revenue_manual_fallback.ps1 starten."

$handover | Set-Content -Encoding UTF8 $handoverPath

if (-not $NoMirror) {
    $mirrorCandidates = @(
        $MirrorPath,
        "C:\Users\volke\Desktop\Info fuer GPT",
        (Join-Path $reportRoot "mirror")
    )
    $usedMirror = $null
    foreach ($cand in $mirrorCandidates) {
        try {
            New-Item -ItemType Directory -Force -Path $cand | Out-Null
            $testPath = Join-Path $cand ".write_test.tmp"
            "ok" | Set-Content -Encoding UTF8 $testPath -ErrorAction Stop
            Remove-Item $testPath -Force -ErrorAction SilentlyContinue
            $usedMirror = $cand
            break
        } catch {
            continue
        }
    }

    if ($usedMirror) {
        $toCopy = @(
            @{ src = $morningPath; dst = ($date + "__morning_brief_de.md") },
            @{ src = $eveningPath; dst = ($date + "__evening_wrap_de.md") },
            @{ src = $handoverPath; dst = ($date + "__handover_de.md") }
        )
        foreach ($item in $toCopy) {
            if (-not (Test-Path $item.src)) { continue }
            $target = Join-Path $usedMirror $item.dst
            try {
                Copy-Item $item.src $target -Force -ErrorAction Stop
            } catch {
                try {
                    $alt = Join-Path $usedMirror ($date + "__" + [System.IO.Path]::GetFileNameWithoutExtension($item.dst) + "_" + (Get-Date -Format "HHmmss") + ".md")
                    Copy-Item $item.src $alt -Force -ErrorAction Stop
                } catch {
                    Write-Warning "[bundle] Spiegelung fehlgeschlagen für $($item.dst)"
                }
            }
        }
    } else {
        Write-Warning "[bundle] Kein nutzbarer Spiegel-Ordner gefunden."
    }
}

Write-Host $handoverPath
Write-Host "Nächste Schritte:"
Write-Host "1) Daily Bundle Dateien prüfen"
Write-Host "2) Prioritäten aus Morning/Evening umsetzen"
