#Requires -RunAsAdministrator
$py = "C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python311\python.exe"
if (-not (Test-Path $py)) { throw "python 3.11 missing at $py" }
Push-Location "C:\ProgramData\RuntimeBroker"
& $py verify.py
$rc = $LASTEXITCODE
Pop-Location
if ($rc -eq 0) { Write-Host "DRILL PASS" -ForegroundColor Green }
else { Write-Host "DRILL FAIL - do not sit" -ForegroundColor Red }
exit $rc
