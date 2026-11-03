param([switch]$Production)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Run scripts/setup.ps1 first.' }
foreach ($port in @(3000, 8000, 5050)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port is already in use. Stop your existing UniRide processes before running this script."
    }
}
Get-Content -LiteralPath (Join-Path $projectRoot '.env') | ForEach-Object {
    if ($_ -match '^([A-Z_]+)=(.*)$') { [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process') }
}
$certRoot = Join-Path $projectRoot '.local\certs'
if (Test-Path -LiteralPath (Join-Path $certRoot 'client.key')) {
    $env:DSA_REQUIRE_MTLS='true'
    $env:DSA_SERVER_CERT=Join-Path $certRoot 'server.crt'
    $env:DSA_SERVER_KEY=Join-Path $certRoot 'server.key'
    $env:DSA_CA_CERT=Join-Path $certRoot 'ca.crt'
    $env:DSA_CLIENT_CERT=Join-Path $certRoot 'client.crt'
    $env:DSA_CLIENT_KEY=Join-Path $certRoot 'client.key'
    $env:DSA_SERVICE_URL='https://127.0.0.1:5050'
} else {
    $env:ASPNETCORE_URLS='http://127.0.0.1:5050'
}
$localRoot = Join-Path $projectRoot '.local'
New-Item -ItemType Directory -Force -Path $localRoot | Out-Null
dotnet build dsa_service_csharp/UniRide.DSA.csproj --verbosity quiet
if ($LASTEXITCODE -ne 0) { throw 'C# build failed.' }
$processes = @()
if ($Production) {
    $standaloneRoot = Join-Path $projectRoot 'frontend\.next\standalone'
    if (-not (Test-Path -LiteralPath (Join-Path $standaloneRoot 'server.js'))) { throw 'Run npm run build --prefix frontend first.' }
    foreach ($pair in @(@('frontend\.next\static', '.next\static'), @('frontend\public', 'public'))) {
        $destination = Join-Path $standaloneRoot $pair[1]
        New-Item -ItemType Directory -Force -Path $destination | Out-Null
        Get-ChildItem -LiteralPath (Join-Path $projectRoot $pair[0]) -Force | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $destination -Recurse -Force }
    }
    $env:HOSTNAME='127.0.0.1'
    $env:PORT='3000'
    $frontendArgs=@('.next/standalone/server.js')
} else {
    $frontendArgs=@('node_modules/next/dist/bin/next','dev','--hostname','127.0.0.1')
}
try {
    $processes += Start-Process -FilePath (Get-Command dotnet).Source -ArgumentList @('"'+(Join-Path $projectRoot 'dsa_service_csharp\bin\Debug\net10.0\UniRide.DSA.dll')+'"') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $localRoot 'dsa.log') -RedirectStandardError (Join-Path $localRoot 'dsa-error.log')
    $processes += Start-Process -FilePath $pythonPath -ArgumentList @('-m','uvicorn','uniride.asgi:application','--host','127.0.0.1','--port','8000') -WorkingDirectory (Join-Path $projectRoot 'backend_django') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $localRoot 'backend.log') -RedirectStandardError (Join-Path $localRoot 'backend-error.log')
    $processes += Start-Process -FilePath (Get-Command node).Source -ArgumentList $frontendArgs -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $localRoot 'frontend.log') -RedirectStandardError (Join-Path $localRoot 'frontend-error.log')
    $processes | Select-Object Id,StartTime,Path | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $localRoot 'processes.json')
    Write-Host 'UniRide is starting at http://127.0.0.1:3000. Logs and process IDs are in .local.'
} catch {
    foreach ($process in $processes) { Stop-Process -Id $process.Id -ErrorAction SilentlyContinue }
    throw
}

