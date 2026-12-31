$ErrorActionPreference = 'Stop'
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker is required. Install Docker Desktop with Docker Compose, then run this script again.'
}

docker compose version | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose v2 ('docker compose') is required."
}

docker info | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw 'Docker Desktop is installed but its engine is not running. Start Docker Desktop and retry.'
}

if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
    Write-Host 'Created .env from .env.example. Add SMTP settings there when you want OTP emails delivered.'
}

Write-Host 'Building and starting the Appart3D API and frontend...'
docker compose up --build -d
if ($LASTEXITCODE -ne 0) {
    docker compose logs --tail=80
    throw 'Docker could not start Appart3D. Review the container logs above.'
}

$Ready = $false
for ($Attempt = 0; $Attempt -lt 60; $Attempt++) {
    try {
        $Api = Invoke-RestMethod -Uri 'http://localhost:8000/api/health' -TimeoutSec 2
        $Web = Invoke-WebRequest -Uri 'http://localhost:5173/' -TimeoutSec 2
        if ($Api.status -eq 'ok' -and $Web.StatusCode -eq 200) {
            $Ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}

if (-not $Ready) {
    docker compose logs --tail=80
    throw 'Appart3D did not become ready. Review the container logs above.'
}

Write-Host ''
Write-Host 'Appart3D is ready: http://localhost:5173' -ForegroundColor Green
Write-Host 'API documentation: http://localhost:8000/docs'
Write-Host 'Stop the services with: docker compose down'
Start-Process 'http://localhost:5173'
