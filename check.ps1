Write-Host "=== VO3LK3R SETUP CHECK ===`n"

$tools = @{
  "Python" = "python --version"
  "pip"    = "pip --version"
  "Git"    = "git --version"
  "Node"   = "node --version"
  "npm"    = "npm --version"
  "VS Code" = "code --version"
}

foreach ($t in $tools.Keys) {
  try {
    $out = Invoke-Expression $tools[$t] 2>$null
    Write-Host "[OK] $t -> $out"
  } catch {
    Write-Host "[MISSING] $t"
  }
}

Write-Host "`n--- Folder Check ---"
$folders = @(
  "..\..\00_INBOX",
  "..\..\01_ADMIN_BEHOERDEN",
  "..\..\02_PROJECTS",
  "..\..\03_DOCUMENTS",
  "..\..\04_CONTENT",
  "..\..\05_PRODUCTS",
  "..\..\06_AUTOMATION",
  "..\..\07_FINANZEN",
  "..\..\08_ASSETS",
  "..\..\09_EXPORT"
)

foreach ($f in $folders) {
  if (Test-Path $f) {
    Write-Host "[OK] $f"
  } else {
    Write-Host "[MISSING] $f"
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
    if ($installed -contains $ext) {
      Write-Host "[OK] $ext"
    } else {
      Write-Host "[MISSING] $ext"
    }
  }
} catch {
  Write-Host "[ERROR] Could not check VS Code extensions"
}

Write-Host "`n=== CHECK DONE ==="
