param(
  [string]$SkillsRoot = "C:\Users\volke\ai-skills-hub\skills",
  [string]$OutputDir = "docs\audit"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $SkillsRoot)) {
  Write-Host "Fehler: SkillsRoot nicht gefunden: $SkillsRoot"
  exit 1
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$reportPath = Join-Path $OutputDir "SKILL_ACTIVATION_REPORT.md"
$activePath = Join-Path $OutputDir "skills_active.json"

$skills = Get-ChildItem -Path $SkillsRoot -Directory | Sort-Object Name
$results = @()

foreach ($dir in $skills) {
  $name = $dir.Name
  $skillFile = Join-Path $dir.FullName "SKILL.md"

  if (-not (Test-Path $skillFile)) {
    $results += [pscustomobject]@{
      skill = $name
      status = "uebersprungen"
      reason = "SKILL.md fehlt"
      path = $skillFile
    }
    continue
  }

  $content = Get-Content -Raw $skillFile
  $hasFrontmatter = $content -match "(?s)^---\s*\r?\n.*?\r?\n---"
  $hasName = $content -match "(?m)^name:\s*.+$"
  $hasDesc = $content -match "(?m)^description:\s*.+$"

  if ($hasFrontmatter -and $hasName -and $hasDesc) {
    $results += [pscustomobject]@{
      skill = $name
      status = "aktiv"
      reason = "Validierung ok"
      path = $skillFile
    }
  }
  else {
    $missing = @()
    if (-not $hasFrontmatter) { $missing += "Frontmatter" }
    if (-not $hasName) { $missing += "name" }
    if (-not $hasDesc) { $missing += "description" }

    $results += [pscustomobject]@{
      skill = $name
      status = "uebersprungen"
      reason = "Fehlt: $($missing -join ', ')"
      path = $skillFile
    }
  }
}

$active = $results | Where-Object { $_.status -eq "aktiv" }
$inactive = $results | Where-Object { $_.status -ne "aktiv" }
$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

$md = @()
$md += "# SKILL_ACTIVATION_REPORT"
$md += ""
$md += "Stand: $ts"
$md += ""
$md += "## Zusammenfassung"
$md += "- Gesamt: $($results.Count)"
$md += "- Aktiv: $($active.Count)"
$md += "- Uebersprungen: $($inactive.Count)"
$md += ""
$md += "## Aktiv"
if ($active.Count -gt 0) {
  foreach ($r in $active) {
    $md += ('- [OK] `{0}` (`{1}`)' -f $r.skill, $r.path)
  }
} else {
  $md += "- Keine"
}
$md += ""
$md += "## Uebersprungen"
if ($inactive.Count -gt 0) {
  foreach ($r in $inactive) {
    $md += ('- [WARN] `{0}`: {1}' -f $r.skill, $r.reason)
  }
} else {
  $md += "- Keine"
}

$md -join "`n" | Set-Content -Encoding UTF8 $reportPath

$activeJson = [pscustomobject]@{
  generated_at = $ts
  skills_root = $SkillsRoot
  active_count = $active.Count
  skills = @($active | ForEach-Object {
    [pscustomobject]@{
      name = $_.skill
      skill_file = $_.path
      status = $_.status
    }
  })
}

$activeJson | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 $activePath

Write-Host "Fertig."
Write-Host "Report: $reportPath"
Write-Host "Aktive Skills JSON: $activePath"
Write-Host "Aktiv: $($active.Count) / Gesamt: $($results.Count)"
