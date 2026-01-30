param(
  [Parameter(Mandatory=$true)][string]$Root
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function New-Dir($p) { New-Item -ItemType Directory -Force -Path $p | Out-Null }

# --- Skip folders that are usually generated/huge and can trigger long-path issues
$SkipDirNames = @(
  "reports", "node_modules", ".git", "out",
  ".venv", "venv",
  "dist", "build", "coverage",
  ".next", ".turbo", ".vite",
  "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"
)

# match a path segment like \reports\ or /reports/
$SkipSegRegex = '(^|[\\/])(' + (($SkipDirNames | ForEach-Object {[regex]::Escape($_)}) -join '|') + ')([\\/]|$)'

# keep margin below classic MAX_PATH; adjust if you enabled long paths in Windows
$MaxSafePathLen = 240

function Should-SkipDir([string]$fullPath) {
  return ($fullPath -match $SkipSegRegex)
}

function Get-FilesSafe([string]$root, [string]$logLongPath) {
  $stack = New-Object 'System.Collections.Generic.Stack[string]'
  $stack.Push($root)

  while ($stack.Count -gt 0) {
    $dir = $stack.Pop()

    if ($dir.Length -gt $MaxSafePathLen) {
      Add-Content -Encoding utf8 $logLongPath ("SKIP_DIR_LONGPATH`t" + $dir)
      continue
    }
    if (Should-SkipDir $dir) { continue }

    # subdirs
    $subdirs = Get-ChildItem -LiteralPath $dir -Directory -Force -ErrorAction SilentlyContinue -WarningAction SilentlyContinue
    foreach ($sd in $subdirs) {
      if ($sd.FullName.Length -gt $MaxSafePathLen) {
        Add-Content -Encoding utf8 $logLongPath ("SKIP_DIR_LONGPATH`t" + $sd.FullName)
        continue
      }
      if (Should-SkipDir $sd.FullName) { continue }
      $stack.Push($sd.FullName)
    }

    # files
    $files = Get-ChildItem -LiteralPath $dir -File -Force -ErrorAction SilentlyContinue -WarningAction SilentlyContinue
    foreach ($f in $files) {
      if ($f.FullName.Length -gt $MaxSafePathLen) {
        Add-Content -Encoding utf8 $logLongPath ("SKIP_FILE_LONGPATH`t" + $f.FullName)
        continue
      }
      $f
    }
  }
}

$ts   = Get-Date -Format "yyyyMMdd_HHmmss"
$out  = Join-Path $Root "out\SUPPORTPACKS\SUPPORTPACK_$ts"
New-Dir $out
$logLong = Join-Path $out "long_path_skips.txt"
"kind`tpath" | Out-File -Encoding utf8 $logLong

# --- 0) Basic info
@"
root: $Root
created: $(Get-Date -Format o)
machine: $env:COMPUTERNAME
user: $env:USERNAME
"@ | Out-File -Encoding utf8 (Join-Path $out "scan_info.txt")

# --- 1) Git snapshot (if repo)
$gitOk = $false
try {
  Push-Location $Root
  if (Test-Path (Join-Path $Root ".git")) {
    $gitOk = $true
    git rev-parse --is-inside-work-tree 2>$null | Out-File -Encoding utf8 (Join-Path $out "git_is_repo.txt")
    git status --porcelain=v1 | Out-File -Encoding utf8 (Join-Path $out "git_status_porcelain.txt")
    git status | Out-File -Encoding utf8 (Join-Path $out "git_status.txt")
    git branch -vv | Out-File -Encoding utf8 (Join-Path $out "git_branches.txt")
    git remote -v | Out-File -Encoding utf8 (Join-Path $out "git_remotes.txt")
    git log -n 30 --decorate --oneline | Out-File -Encoding utf8 (Join-Path $out "git_log_30.txt")

    # ignored/untracked preview (NO delete)
    git clean -ndX | Out-File -Encoding utf8 (Join-Path $out "git_clean_ignored_preview.txt")
    git clean -nd  | Out-File -Encoding utf8 (Join-Path $out "git_clean_untracked_preview.txt")
  }
} catch {
  $_ | Out-File -Encoding utf8 (Join-Path $out "git_error.txt")
} finally {
  Pop-Location
}

# --- 2) Top-level sizes (fast & enough to spot node_modules/.venv/out)
$top = Get-ChildItem -LiteralPath $Root -Force | Where-Object { $_.Name -ne "out" }  # avoid recursion loops
$topRows = foreach ($item in $top) {
  if ($item.PSIsContainer) {
      $bytes = 0
    try {
      $bytes = (Get-FilesSafe $item.FullName $logLong |
                Measure-Object -Property Length -Sum).Sum
    } catch {}
    [pscustomobject]@{
      type="dir"; path=$item.FullName; bytes=[int64]$bytes
    }
  } else {
    [pscustomobject]@{
      type="file"; path=$item.FullName; bytes=[int64]$item.Length
    }
  }
}
$topRows | Sort-Object bytes -Descending | Export-Csv -NoTypeInformation -Encoding utf8 (Join-Path $out "top_level_sizes.csv")

# --- 3) Full file manifest (safe walker, no contents)
$manifest = Join-Path $out "manifest.tsv"
"rel_path`tbytes`tlast_write_utc`textension" | Out-File -Encoding utf8 $manifest

$allFiles = Get-FilesSafe -root $Root -logLongPath $logLong

foreach ($file in $allFiles) {
  $rel = $file.FullName.Substring($Root.Length).TrimStart('\')
  $ext = $file.Extension
  "$rel`t$($file.Length)`t$($file.LastWriteTimeUtc.ToString('o'))`t$ext" | Out-File -Append -Encoding utf8 $manifest
}

# --- 4) Top 400 biggest files
$allFiles |
  Sort-Object Length -Descending |
  Select-Object -First 400 FullName, Length, LastWriteTimeUtc |
  Export-Csv -NoTypeInformation -Encoding utf8 (Join-Path $out "top_400_files.csv")

# --- 5) Extension histogram
$allFiles |
  Group-Object Extension |
  ForEach-Object { [pscustomobject]@{ extension = $_.Name; count = $_.Count } } |
  Sort-Object count -Descending |
  Export-Csv -NoTypeInformation -Encoding utf8 (Join-Path $out "extensions_by_count.csv")

# --- 6) Potential secret files (names only)
$secretNamePatterns = @("*.env","*.pem","*.key","*id_rsa*","*.pfx","*.p12","*secrets*","*token*","*apikey*","*api_key*","*password*")
$hits = foreach ($pat in $secretNamePatterns) {
  Get-FilesSafe $Root $logLong |
    Where-Object { $_.Name -like $pat } |
    Select-Object FullName
}
$hits | Sort-Object FullName -Unique | Out-File -Encoding utf8 (Join-Path $out "secret_filename_hits.txt")

# --- 7) ZIP
$zip = Join-Path $Root ("out\SUPPORTPACKS\SUPPORTPACK_{0}.zip" -f $ts)
if (Test-Path $zip) { Remove-Item -Force $zip }
Compress-Archive -Path (Join-Path $out "*") -DestinationPath $zip -CompressionLevel Optimal

"Created: $zip" | Out-File -Encoding utf8 (Join-Path $out "DONE.txt")
Write-Host "SupportPack ZIP created:`n$zip"
