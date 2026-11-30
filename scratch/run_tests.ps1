Set-Location c:\Users\ayush\OneDrive\Desktop\SwasthaSaathi
# Start server as a background job
$job = Start-Job -ScriptBlock {
    Set-Location c:\Users\ayush\OneDrive\Desktop\SwasthaSaathi
    .venv\Scripts\uvicorn app:app --host 127.0.0.1 --port 8000 --log-level warning 2>&1
}
# Wait for server to be ready
$ready = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/healthz" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        if ($r.StatusCode -eq 200) { $ready = $true; break }
    } catch {}
}
if (-not $ready) { Write-Host "SERVER DID NOT START"; Stop-Job $job; Remove-Job $job; exit 1 }
Write-Host "Server ready. Running smoke tests..."
.venv\Scripts\python tests\smoke.py
$smokeExit = $LASTEXITCODE
Stop-Job $job
Remove-Job $job
exit $smokeExit
