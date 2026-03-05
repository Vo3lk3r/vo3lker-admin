param()

$ErrorActionPreference = "Stop"

$prefix = "VO3LK3R-"
$tasks = Get-ScheduledTask -TaskName "$prefix*" -ErrorAction SilentlyContinue

if (-not $tasks) {
  Write-Host "No tasks found with prefix $prefix"
  exit 0
}

$rows = foreach ($task in $tasks) {
  $info = Get-ScheduledTaskInfo -TaskName $task.TaskName -TaskPath $task.TaskPath
  [PSCustomObject]@{
    TaskName = $task.TaskName
    State = $task.State
    LastRunTime = $info.LastRunTime
    NextRunTime = $info.NextRunTime
    LastTaskResult = $info.LastTaskResult
  }
}

$rows | Sort-Object TaskName | Format-Table -AutoSize
