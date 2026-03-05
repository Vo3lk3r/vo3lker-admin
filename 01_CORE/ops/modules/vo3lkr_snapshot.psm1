Set-StrictMode -Version 2.0

function Resolve-Vo3lkrFullPath {
  param(
    [Parameter(Mandatory = $true)][string]$Path
  )

  return [System.IO.Path]::GetFullPath($Path).TrimEnd('\\')
}

function Test-Vo3lkrPathUnderOrEqual {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$BasePath
  )

  if (-not $Path.StartsWith($BasePath, [System.StringComparison]::OrdinalIgnoreCase)) {
    return $false
  }

  if ($Path.Length -eq $BasePath.Length) {
    return $true
  }

  return $Path[$BasePath.Length] -eq '\\'
}

function Copy-Vo3lkrSnapshotSafe {
  [CmdletBinding()]
  param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][string]$SnapshotTarget,
    [Parameter(Mandatory = $true)][ValidateSet('DRYRUN','APPLY')][string]$Mode,
    [string[]]$AdditionalExcludes
  )

  $rootPath = Resolve-Vo3lkrFullPath -Path $Root
  $snapshotPath = Resolve-Vo3lkrFullPath -Path $SnapshotTarget
  $secretsPath = Resolve-Vo3lkrFullPath -Path (Join-Path $Root '01_SYSTEM\SECRETS')
  $backupPath = Resolve-Vo3lkrFullPath -Path (Join-Path $Root '05_BACKUP')

  $excludeList = New-Object System.Collections.Generic.List[string]
  $excludeList.Add($secretsPath) | Out-Null
  $excludeList.Add($backupPath) | Out-Null

  if ($AdditionalExcludes) {
    foreach ($rawExclude in $AdditionalExcludes) {
      if ([string]::IsNullOrWhiteSpace($rawExclude)) { continue }
      $excludeList.Add((Resolve-Vo3lkrFullPath -Path $rawExclude)) | Out-Null
    }
  }

  if ($Mode -eq 'DRYRUN') {
    return [pscustomobject]@{
      Mode = $Mode
      Root = $rootPath
      SnapshotTarget = $snapshotPath
      Excludes = $excludeList.ToArray()
      FilesCopied = 0
      DirectoriesCreated = 0
    }
  }

  $stats = [pscustomobject]@{
    Mode = $Mode
    Root = $rootPath
    SnapshotTarget = $snapshotPath
    Excludes = $excludeList.ToArray()
    FilesCopied = 0
    DirectoriesCreated = 0
  }

  $dirStack = New-Object System.Collections.Generic.Stack[object]
  $dirStack.Push((Get-Item -LiteralPath $rootPath -Force -ErrorAction Stop))

  while ($dirStack.Count -gt 0) {
    $currentDir = $dirStack.Pop()
    $currentPath = Resolve-Vo3lkrFullPath -Path $currentDir.FullName

    $skipCurrent = $false
    foreach ($excludedPath in $excludeList) {
      if (Test-Vo3lkrPathUnderOrEqual -Path $currentPath -BasePath $excludedPath) {
        $skipCurrent = $true
        break
      }
    }
    if ($skipCurrent) { continue }

    if (-not $currentPath.Equals($rootPath, [System.StringComparison]::OrdinalIgnoreCase)) {
      $relativeDir = $currentPath.Substring($rootPath.Length).TrimStart('\\')
      if (-not [string]::IsNullOrWhiteSpace($relativeDir)) {
        $destinationDir = Join-Path $snapshotPath $relativeDir
        if (-not (Test-Path -LiteralPath $destinationDir)) {
          New-Item -ItemType Directory -Force -Path $destinationDir -ErrorAction Stop | Out-Null
          $stats.DirectoriesCreated = $stats.DirectoriesCreated + 1
        }
      }
    }

    $children = Get-ChildItem -LiteralPath $currentDir.FullName -Force -ErrorAction Stop
    foreach ($child in $children) {
      $childPath = Resolve-Vo3lkrFullPath -Path $child.FullName

      $skipChild = $false
      foreach ($excludedPath in $excludeList) {
        if (Test-Vo3lkrPathUnderOrEqual -Path $childPath -BasePath $excludedPath) {
          $skipChild = $true
          break
        }
      }
      if ($skipChild) { continue }

      if ($child.PSIsContainer) {
        $dirStack.Push($child)
        continue
      }

      $relativeFile = $childPath.Substring($rootPath.Length).TrimStart('\\')
      if ([string]::IsNullOrWhiteSpace($relativeFile)) { continue }

      $destinationFile = Join-Path $snapshotPath $relativeFile
      $destinationFileDir = Split-Path -Path $destinationFile -Parent
      if (-not (Test-Path -LiteralPath $destinationFileDir)) {
        New-Item -ItemType Directory -Force -Path $destinationFileDir -ErrorAction Stop | Out-Null
        $stats.DirectoriesCreated = $stats.DirectoriesCreated + 1
      }

      try {
        Copy-Item -LiteralPath $childPath -Destination $destinationFile -Force -ErrorAction Stop
        $stats.FilesCopied = $stats.FilesCopied + 1
      }
      catch {
        throw
      }
    }
  }

  return $stats
}

Export-ModuleMember -Function Copy-Vo3lkrSnapshotSafe
