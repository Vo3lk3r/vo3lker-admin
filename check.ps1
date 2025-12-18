Write-Host "=== VO3LK3R SETUP CHECK ===`n"

$originalLocation = Get-Location
try {
  Set-Location -Path $PSScriptRoot

  function Get-RepoRoot {
    $scriptRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path
    try {
      $git = Get-Command git -ErrorAction SilentlyContinue
      if ($git) {
        $gitRoot = & git -C $scriptRoot rev-parse --show-toplevel 2>$null
        if ($LASTEXITCODE -eq 0 -and $gitRoot) { return (Resolve-Path -LiteralPath $gitRoot).Path }
      }
    }
    catch { }
    return $scriptRoot
  }

  $repoRoot = Get-RepoRoot

  $folderSpecPath = Join-Path $repoRoot 'vo3lkr_folders.ps1'
  try {
    . $folderSpecPath
    $folderSpec = Get-Vo3lkrFolderSpec
  }
  catch {
    throw "Failed to load folder spec: $folderSpecPath. Error: $($_.Exception.Message)"
  }
  $parentDir = Split-Path -Parent $repoRoot
  $parentName = Split-Path -Leaf $parentDir
  $vo3lkrRoot = $null
  if ($parentName -ieq '02_PROJECTS') {
    $vo3lkrRoot = Split-Path -Parent $parentDir
  }

  $tools = @{
    "Python"  = "python --version"
    "pip"     = "pip --version"
    "Git"     = "git --version"
    "Node"    = "node --version"
    "npm"     = "npm --version"
    "VS Code" = "code --version"
  }

  foreach ($t in $tools.Keys) {
    try {
      $out = Invoke-Expression $tools[$t] 2>$null
      Write-Host "[OK] $t -> $out"
    }
    catch {
      Write-Host "[MISSING] $t"
    }
  }

  function Write-FolderStatus {
    param(
      [Parameter(Mandatory = $true)][string]$Label,
      [Parameter(Mandatory = $true)][string]$Path
    )

    if (Test-Path -LiteralPath $Path) {
      Write-Host "[OK] $Label"
    }
    else {
      Write-Host "[MISSING] $Label"
    }
  }

  # Runtime output directories are intentionally gitignored.
  # Ensure they exist before the repo structure check to avoid noisy [MISSING] lines on clean checkouts/worktrees.
  foreach ($dirName in @('out', 'output', 'exports')) {
    $p = Join-Path $repoRoot $dirName
    New-Item -ItemType Directory -Path $p -Force | Out-Null
  }

  Write-Host "`n--- Repo Structure Check ---"
  $repoChecks = @(
    @{ Label = 'main.py'; Path = (Join-Path $repoRoot 'main.py') },
    @{ Label = 'requirements.txt'; Path = (Join-Path $repoRoot 'requirements.txt') },
    @{ Label = 'src/'; Path = (Join-Path $repoRoot 'src') },
    @{ Label = 'src/automation.py'; Path = (Join-Path $repoRoot 'src\automation.py') },
    @{ Label = 'src/vo3lkr_template_pdf.py'; Path = (Join-Path $repoRoot 'src\vo3lkr_template_pdf.py') },
    @{ Label = 'src/make_pdf.py'; Path = (Join-Path $repoRoot 'src\make_pdf.py') },
    @{ Label = 'templates/'; Path = (Join-Path $repoRoot 'templates') },
    @{ Label = 'data/'; Path = (Join-Path $repoRoot 'data') },
    @{ Label = 'output/'; Path = (Join-Path $repoRoot 'output') },
    @{ Label = 'out/'; Path = (Join-Path $repoRoot 'out') },
    @{ Label = 'tests/'; Path = (Join-Path $repoRoot 'tests') },
    @{ Label = 'tests/run.py'; Path = (Join-Path $repoRoot 'tests\run.py') }
  )

  foreach ($c in $repoChecks) {
    Write-FolderStatus -Label $c.Label -Path $c.Path
  }

  Write-Host "`n--- Vo3lk3r Folder Check ---"
  if (-not $vo3lkrRoot) {
    Write-Host "[INFO] Vo3lk3r root not detected (expected this repo under <Vo3lk3r>\\02_PROJECTS\\...). Skipping global folder checks."
  }
  else {
    foreach ($name in $folderSpec.RootFolders) {
      $p = Join-Path $vo3lkrRoot $name
      Write-FolderStatus -Label $name -Path $p
    }

    Write-Host "`n--- Vo3lk3r Bootstrap Outputs ---"
    foreach ($rel in $folderSpec.SystemSubfolders) {
      $p = Join-Path $vo3lkrRoot $rel
      if (Test-Path -LiteralPath $p) {
        Write-Host "[OK] $p"
      }
      else {
        Write-Host "[MISSING] $p (run: $($folderSpec.BootstrapHint))"
      }
    }

    $baseDir = Join-Path $vo3lkrRoot '01_SYSTEM\\base'
    foreach ($doc in $folderSpec.BaseDocs) {
      $p = Join-Path $baseDir $doc
      if (Test-Path -LiteralPath $p) {
        Write-Host "[OK] $p"
      }
      else {
        Write-Host "[MISSING] $p (run: $($folderSpec.BootstrapHint))"
      }
    }

    Write-Host "`n--- Vo3lk3r Registers (CSV) ---"
    $registersDir = Join-Path $vo3lkrRoot '01_SYSTEM\\registers'
    if (-not (Test-Path -LiteralPath $registersDir)) {
      Write-Host "[MISSING] $registersDir (run: $($folderSpec.BootstrapHint))"
    }
    else {
      foreach ($reg in $folderSpec.Registers) {
        $csvPath = Join-Path $registersDir ("{0}.csv" -f $reg.Name)
        if (-not (Test-Path -LiteralPath $csvPath)) {
          Write-Host "[MISSING] $csvPath (run: $($folderSpec.BootstrapHint))"
          continue
        }

        $header = ''
        try {
          $header = (Get-Content -LiteralPath $csvPath -TotalCount 1 -ErrorAction Stop) -join ''
          $header = $header.Trim()
        }
        catch {
          $header = ''
        }

        if (-not $header) {
          Write-Host "[MISSING] $csvPath -> empty header row (run: $($folderSpec.BootstrapHint))"
          continue
        }

        Write-Host "[OK] $csvPath -> header ok"
        if ($reg.Header -and ($header -ne $reg.Header)) {
          Write-Host "[WARN] $csvPath -> header differs from expected" -ForegroundColor Yellow
        }
      }
    }

    Write-Host "`n--- Vo3lk3r Schemas (JSON) ---"
    foreach ($rel in $folderSpec.SchemaFiles) {
      $p = Join-Path $vo3lkrRoot $rel
      if (Test-Path -LiteralPath $p) {
        Write-Host "[OK] $p"
      }
      else {
        Write-Host "[MISSING] $p (run: $($folderSpec.BootstrapHint))"
      }
    }
  }

  Write-Host "`n--- VS Code Extensions Check ---"
  $extensions = @(
    "ms-python.python",
    "ms-vscode.vscode-json",
    "ms-vscode.powershell"
  )

  try {
    $installed = (code --list-extensions) -split "`n" | ForEach-Object { $_.Trim() }
    foreach ($ext in $extensions) {
      if ($ext -eq 'ms-vscode.vscode-json') {
        Write-Host "[INFO] $ext -> JSON language features are built into VS Code; this Marketplace extension may not exist anymore."
        continue
      }

      if ($installed -contains $ext) {
        Write-Host "[OK] $ext"
      }
      else {
        Write-Host "[MISSING] $ext (install: code --install-extension $ext --force)"
      }
    }
  }
  catch {
    Write-Host "[ERROR] Could not check VS Code extensions. Is 'code' available on PATH? In VS Code: Cmd Palette -> Shell Command: Install 'code' command in PATH."
  }

  Write-Host "`n=== CHECK DONE ==="

}
finally {
  Set-Location -Path $originalLocation
}
