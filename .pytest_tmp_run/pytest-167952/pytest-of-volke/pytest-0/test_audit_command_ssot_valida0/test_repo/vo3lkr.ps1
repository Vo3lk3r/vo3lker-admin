param([ValidateSet('doctor', 'verify', 'audit', 'help')] [string]$Command)
Write-Host "Command: $Command"
