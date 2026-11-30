param([switch]$Browser)
# Run from any folder. Start the application in a separate terminal first.
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Create .venv and install requirements-dev.txt first.' }
& $Python -m pytest tests/test_backend.py tests/test_teachback.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python tests/smoke.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python tests/full_api_test.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($Browser) {
    & $Python tests/browser.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $Python tests/journey.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $Python tests/recheck.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
exit 0
