$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) { python -m venv .venv }
if ($LASTEXITCODE -ne 0) { throw 'Python virtual environment creation failed.' }
& .\.venv\Scripts\python.exe -m pip install -r backend_django/requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }
& .\.venv\Scripts\python.exe scripts/configure.py
if ($LASTEXITCODE -ne 0) { throw 'Configuration failed.' }
& .\.venv\Scripts\python.exe backend_django/manage.py migrate --noinput
if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }
& .\.venv\Scripts\python.exe backend_django/manage.py seed_demo --students 3000 --month 2026-09
if ($LASTEXITCODE -ne 0) { throw 'Dataset generation failed.' }
& .\.venv\Scripts\python.exe scripts/validate_dataset.py
if ($LASTEXITCODE -ne 0) { throw 'Dataset validation failed.' }
if (-not (Test-Path -LiteralPath '.local\certs\ca.crt')) { & .\.venv\Scripts\python.exe scripts/create_certificates.py }
if ($LASTEXITCODE -ne 0) { throw 'Certificate generation failed.' }
Push-Location frontend
try { npm ci; if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' } }
finally { Pop-Location }
dotnet build dsa_service_csharp/UniRide.DSA.csproj --verbosity quiet
if ($LASTEXITCODE -ne 0) { throw 'C# build failed.' }
Write-Host 'Setup complete. Run scripts/run-local.ps1. Demo accounts are in .local/demo-credentials.json.'

