# Run Broker Brain locally (Windows PowerShell)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example - set INDIVIDUAL_APP_API_KEY and BROKER_BRAIN_API_KEY."
}

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

$port = 8788
$hostBind = "127.0.0.1"
if (Test-Path ".env") {
    $portMatch = Select-String -Path ".env" -Pattern '^\s*BROKER_BRAIN_PORT\s*=\s*(\d+)\s*$' | Select-Object -First 1
    if ($portMatch) { $port = [int]$portMatch.Matches[0].Groups[1].Value }
    $hostMatch = Select-String -Path ".env" -Pattern '^\s*BROKER_BRAIN_HOST\s*=\s*(\S+)\s*$' | Select-Object -First 1
    if ($hostMatch) { $hostBind = $hostMatch.Matches[0].Groups[1].Value.Trim() }
}

& .\.venv\Scripts\pip.exe install -r requirements.txt -q
Write-Host "Starting Broker Brain on $hostBind`:$port (health: /v1/health)"
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host $hostBind --port $port --reload
