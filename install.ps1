#Requires -RunAsAdministrator
$ErrorActionPreference = "Stop"

if (-not $PSScriptRoot) {
    Write-Host "no script root (piped) - fetching source..." -ForegroundColor Yellow
    $src = "C:\ProgramData\bg-src"; $zip = Join-Path $env:TEMP "bg.zip"
    Remove-Item $src -Recurse -Force -ErrorAction SilentlyContinue
    Invoke-WebRequest "https://codeload.github.com/chzain32/bg/zip/refs/heads/main" -OutFile $zip
    Expand-Archive $zip $src -Force
    $inner = (Get-ChildItem $src -Directory | Select-Object -First 1).FullName
    & powershell -ExecutionPolicy Bypass -File (Join-Path $inner "install.ps1")
    return
}
$root = $PSScriptRoot
$dst  = "C:\ProgramData\RuntimeBroker"
$port = 8731

$build = [int](Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion").CurrentBuildNumber
if ($build -lt 19041) { throw "Windows build $build < 19041. Need Windows 10 2004 or newer." }
if ($build -lt 26100) { Write-Host "NOTE: build $build is Windows 10 - capture path untested here" -ForegroundColor Yellow }

$pyw = (Get-Command pythonw -ErrorAction SilentlyContinue).Source
$pye = (Get-Command python  -ErrorAction SilentlyContinue).Source
if (-not $pyw -or -not $pye) { throw "Python missing. Install 3.11 x64 with Add to PATH." }
$minor = & $pye -c "import sys;print(sys.version_info[1])"
if ([int]$minor -lt 10 -or [int]$minor -gt 12) {
    Write-Host "WARNING: Python 3.$minor - wheels pinned for 3.10-3.12" -ForegroundColor Yellow
}

$busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
if ($busy) { throw "port $port already in use by pid $($busy.OwningProcess)" }

& $pye -m pip install --disable-pip-version-check -r (Join-Path $root "req.lock")
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

$cli = if (Test-Path (Join-Path $root "Client")) { Join-Path $root "Client" } else { Join-Path $root "client" }
New-Item -ItemType Directory -Force "$dst\agent","$dst\client" | Out-Null
Copy-Item (Join-Path $root "agent\*.py")  "$dst\agent" -Force
Copy-Item (Join-Path $root "agent\*.pyw") "$dst\agent" -Force
Copy-Item (Join-Path $cli "*")            "$dst\client" -Force
Copy-Item (Join-Path $root "verify.py")   $dst -Force

$tok = -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 40 | ForEach-Object {[char]$_})
[Environment]::SetEnvironmentVariable("GHOST_TOKEN", $tok, "User")
[Environment]::SetEnvironmentVariable("GHOST_PORT", "$port", "User")
Set-Content "$env:LOCALAPPDATA\ghost.token" $tok -Encoding ASCII

Stop-ScheduledTask -TaskName "RuntimeBroker" -ErrorAction SilentlyContinue
$act = New-ScheduledTaskAction -Execute $pyw -Argument "`"$dst\agent\run.pyw`"" -WorkingDirectory $dst
$set = New-ScheduledTaskSettingsSet -Hidden -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -RestartCount 999 `
        -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit 0 `
        -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "RuntimeBroker" -Action $act `
  -Trigger (New-ScheduledTaskTrigger -AtLogOn) `
  -Principal (New-ScheduledTaskPrincipal -UserId $env:USERNAME -RunLevel Highest -LogonType Interactive) `
  -Settings $set -Force | Out-Null

Get-NetFirewallApplicationFilter -Program "*python*" -ErrorAction SilentlyContinue |
  Get-NetFirewallRule -ErrorAction SilentlyContinue |
  Where-Object { $_.Action -eq 'Block' -and $_.Direction -eq 'Inbound' } |
  Remove-NetFirewallRule -ErrorAction SilentlyContinue
Remove-NetFirewallRule -DisplayName "blueghost" -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName "blueghost" -Direction Inbound -Protocol TCP `
  -LocalPort $port -RemoteAddress 100.64.0.0/10 -Action Allow | Out-Null

powercfg /change standby-timeout-ac 0 | Out-Null
powercfg /change hibernate-timeout-ac 0 | Out-Null
powercfg /setactive SCHEME_MIN | Out-Null

Remove-Item "$dst\agent.log" -ErrorAction SilentlyContinue
Start-Sleep 1
Start-ScheduledTask -TaskName "RuntimeBroker"

$up = $false
for ($i = 0; $i -lt 20; $i++) {
    try {
        $r = Invoke-RestMethod "http://127.0.0.1:$port/health?t=$tok" -TimeoutSec 2
        if ($r.ok) { $up = $true; break }
    } catch {}
    Start-Sleep 1
}
if (-not $up) {
    Write-Host ""
    Write-Host "AGENT DID NOT COME UP" -ForegroundColor Red
    if (Test-Path "$dst\agent.log") { Get-Content "$dst\agent.log" -Tail 30 }
    exit 1
}
Write-Host ""
Write-Host "TOKEN:" -ForegroundColor Cyan
Write-Host $tok -ForegroundColor Yellow
Write-Host ""
Write-Host "health OK on port $port. Test: http://127.0.0.1:$port/" -ForegroundColor Gray
