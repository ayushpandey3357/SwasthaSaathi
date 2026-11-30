Set-Location c:\Users\ayush\OneDrive\Desktop\SwasthaSaathi

Write-Host "=== STEP 1: Build and start container ==="
docker compose down --remove-orphans 2>&1 | Out-Null
docker compose up --build -d --wait
if ($LASTEXITCODE -ne 0) { Write-Host "DOCKER COMPOSE UP FAILED"; exit 1 }

Write-Host "=== STEP 2: Container health ==="
docker compose ps

Write-Host "=== STEP 3: Tesseract languages in container ==="
docker compose exec -T app tesseract --list-langs

Write-Host "=== STEP 4: Smoke tests in container (includes OCR with Tesseract) ==="
Get-Content -Raw -Encoding UTF8 tests\smoke.py | docker compose exec -T app python -
if ($LASTEXITCODE -ne 0) { Write-Host "SMOKE TESTS FAILED IN CONTAINER"; exit 1 }

Write-Host "=== STEP 5: Healthz endpoint ==="
docker compose exec -T app python -c "
from urllib.request import urlopen
r = urlopen('http://127.0.0.1:8000/healthz', timeout=4)
print('healthz:', r.read().decode())
"

Write-Host "=== STEP 6: Reminder persistence across restart ==="
# Save a reminder
docker compose exec -T app python -c "
import json
from urllib.request import urlopen, Request
req = Request('http://127.0.0.1:8000/api/reminders',
    data=json.dumps({'time':'18:30','demo':True,'confirmed':True}).encode(),
    headers={'Content-Type':'application/json'})
r = urlopen(req, timeout=4)
print('Saved:', r.read().decode())
"
# Restart without removing volume
docker compose restart app
Start-Sleep -Seconds 8
# Verify reminder still there
docker compose exec -T app python -c "
from urllib.request import urlopen
r = urlopen('http://127.0.0.1:8000/api/reminders', timeout=4)
data = r.read().decode()
print('After restart:', data)
import json
items = json.loads(data)
found = any(x['time'] == '18:30' for x in items)
print('Persistence OK:', found)
assert found, 'REMINDER LOST ACROSS RESTART'
# Clean up
from urllib.request import Request
req = Request(f'http://127.0.0.1:8000/api/reminders/{items[0][\"id\"]}', method='DELETE')
urlopen(req, timeout=4)
print('Cleaned up.')
"

Write-Host "=== ALL DOCKER CHECKS PASSED ==="
