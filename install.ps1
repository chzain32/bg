#Requires -RunAsAdministrator
$ErrorActionPreference = "Stop"
$root = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$dst  = "C:\ProgramData\RuntimeBroker"
$py   = "C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python311\python.exe"
$pyw  = "C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python311\pythonw.exe"
$b = [int](Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion").CurrentBuildNumber
if ($b -lt 26100) { throw "build $b below 26100" }
if (-not (Test-Path $pyw)) { throw "python 3.11 missing at $pyw" }
& $py -m pip install --quiet --disable-pip-version-check -r "$root\req.lock"
New-Item -ItemType Directory -Force "$dst\agent","$dst\client" | Out-Null
Copy-Item "$root\agent\*.py","$root\agent\*.pyw" "$dst\agent" -Force
Copy-Item "$root\client\*" "$dst\client" -Force
Copy-Item "$root\verify.py" $dst -Force
$tok = -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 40 | ForEach-Object {[char]$_})
Set-Content "$env:LOCALAPPDATA\ghost.token" $tok
$act = New-ScheduledTaskAction -Execute $pyw -Argument "`"$dst\agent\launch.pyw`""
$set = New-ScheduledTaskSettingsSet -Hidden -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit 0 -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "RuntimeBroker" -Action $act -Trigger (New-ScheduledTaskTrigger -AtLogOn) -Principal (New-ScheduledTaskPrincipal -UserId $env:USERNAME -RunLevel Highest -LogonType Interactive) -Settings $set -Force | Out-Null
Get-NetFirewallRule -Direction Inbound -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -like "*python*" -and $_.Action -eq "Block" } | Remove-NetFirewallRule -ErrorAction SilentlyContinue
Remove-NetFirewallRule -DisplayName "blueghost" -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName "blueghost" -Direction Inbound -Protocol TCP -LocalPort 8731 -RemoteAddress 100.64.0.0/10 -Action Allow -Profile Any | Out-Null
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /setactive SCHEME_MIN
Set-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name ConsentPromptBehaviorAdmin -Value 0
Start-ScheduledTask RuntimeBroker
for ($i = 0; $i -lt 20; $i++) { Start-Sleep -Milliseconds 500; if (Get-NetTCPConnection -LocalPort 8731 -State Listen -ErrorAction SilentlyContinue) { break } }
$ok = [bool](Get-NetTCPConnection -LocalPort 8731 -State Listen -ErrorAction SilentlyContinue)
Write-Host ("listening: " + $ok) -ForegroundColor $(if ($ok) { "Green" } else { "Red" })
if (-not $ok) { Get-Content "$dst\agent.log" -ErrorAction SilentlyContinue; throw "bind failed" }
Write-Host "TOKEN:" -ForegroundColor Cyan
Write-Host $tok -ForegroundColor Yellow
