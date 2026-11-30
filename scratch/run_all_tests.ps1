Set-Location c:\Users\ayush\OneDrive\Desktop\SwasthaSaathi

# Kill anything on 8000 first
$existing = (netstat -ano | Select-String ":8000 .*LISTENING")
if ($existing) {
    $pid8000 = ($existing.ToString().Trim() -split '\s+')[-1]
    if ($pid8000 -match '^\d+$') { Stop-Process -Id $pid8000 -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 1
}

# Start server as a PowerShell job
$job = Start-Job -ScriptBlock {
    Set-Location c:\Users\ayush\OneDrive\Desktop\SwasthaSaathi
    .venv\Scripts\uvicorn app:app --host 127.0.0.1 --port 8000 --log-level warning 2>&1
}

# Wait up to 20s for the server to be ready
$ready = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/healthz" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        if ($r.StatusCode -eq 200) { $ready = $true; break }
    } catch {}
}

if (-not $ready) {
    Write-Host "SERVER DID NOT START"
    Stop-Job $job; Remove-Job $job
    exit 1
}

Write-Host "Server ready at http://127.0.0.1:8000"
Write-Host "--- Running browser tests ---"
$env:BASE_URL = "http://127.0.0.1:8000"
.venv\Scripts\python tests\browser.py
$browserExit = $LASTEXITCODE

Write-Host ""
Write-Host "--- Running smoke tests ---"
.venv\Scripts\python tests\smoke.py
$smokeExit = $LASTEXITCODE

Stop-Job $job; Remove-Job $job

if ($browserExit -eq 0 -and $smokeExit -eq 0) {
    Write-Host "ALL TESTS PASSED"
    exit 0
} else {
    Write-Host "FAILURES: browser=$browserExit smoke=$smokeExit"
    exit 1
}
