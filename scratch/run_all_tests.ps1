# Start the app separately; this script never kills a process on your computer.
& (Join-Path $PSScriptRoot 'run_tests.ps1') -Browser
exit $LASTEXITCODE
