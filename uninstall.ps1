#Requires -RunAsAdministrator
Unregister-ScheduledTask -TaskName "RuntimeBroker" -Confirm:$false -ErrorAction SilentlyContinue
Remove-NetFirewallRule -DisplayName "blueghost" -ErrorAction SilentlyContinue
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force
Remove-Item "C:\ProgramData\RuntimeBroker" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "$env:LOCALAPPDATA\ghost.token" -Force -ErrorAction SilentlyContinue
[Environment]::SetEnvironmentVariable("GHOST_TOKEN", $null, "User")
[Environment]::SetEnvironmentVariable("GHOST_PORT", $null, "User")
[Environment]::SetEnvironmentVariable("GHOST_HOST", $null, "User")
powercfg /setactive SCHEME_BALANCED
Write-Host "removed"
