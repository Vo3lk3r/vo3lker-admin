$ErrorActionPreference="Stop"
# Usage: powershell -File .\scripts\inspect_queries.ps1 .\path\to\queries.json
param([Parameter(Mandatory=$true)][string]$Path)

$raw = Get-Content $Path -Raw
$data = $raw | ConvertFrom-Json

Write-Host "Type:" $data.GetType().FullName

if ($data -is [System.Collections.IEnumerable]) {
  $count = ($data | Measure-Object).Count
  Write-Host "Count:" $count
  $first = $data | Select-Object -First 1
  Write-Host "First keys:" ($first.PSObject.Properties.Name -join ", ")
} else {
  Write-Host "Top keys:" ($data.PSObject.Properties.Name -join ", ")
}

# show possible field names
$props = @{}
if ($data -is [System.Collections.IEnumerable]) {
  foreach ($x in ($data | Select-Object -First 50)) {
    foreach ($p in $x.PSObject.Properties.Name) { $props[$p] = 1 }
  }
} else {
  foreach ($p in $data.PSObject.Properties.Name) { $props[$p] = 1 }
}
Write-Host "Observed fields (sample):" (($props.Keys | Sort-Object) -join ", ")
