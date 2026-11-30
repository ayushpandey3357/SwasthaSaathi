# Docker Desktop must be running. No existing reminders or volumes are deleted.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
python tests/docker_acceptance.py
exit $LASTEXITCODE
