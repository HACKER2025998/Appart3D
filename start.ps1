# Lance tout Appart 3D sous Windows :  powershell -ExecutionPolicy Bypass -File start.ps1
#   start.ps1 stop | logs | test   : arrete, affiche les journaux, lance les tests
param([ValidateSet('start', 'stop', 'logs', 'test')][string]$Action = 'start')
Set-Location $PSScriptRoot
function Fail($text) { Write-Host $text -ForegroundColor Red; exit 1 }

# 1. Verifier Docker
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Fail 'Docker est introuvable. Installez Docker Desktop : https://docs.docker.com/get-docker/' }
docker compose version *> $null
if ($LASTEXITCODE -ne 0) { Fail 'Il manque Docker Compose v2 (inclus dans Docker Desktop).' }
docker info *> $null
if ($LASTEXITCODE -ne 0) { Fail 'Docker ne repond pas. Ouvrez Docker Desktop, attendez son demarrage, puis relancez.' }

if ($Action -eq 'stop') { docker compose down; exit $LASTEXITCODE }
if ($Action -eq 'logs') { docker compose logs -f --tail=100; exit }
if ($Action -eq 'test') {
    docker compose build -q api
    docker compose run --rm --no-deps -v "${PWD}/backend/tests:/app/tests:ro" api sh -c "pip install -q --root-user-action=ignore httpx && python -m unittest discover -s tests"
    exit $LASTEXITCODE
}

# 2. Creer .env au premier lancement, avec une cle propre a ce poste (UTF-8 sans BOM, sinon Compose lit mal la premiere ligne)
if (-not (Test-Path '.env')) {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create(); $rng.GetBytes($bytes); $rng.Dispose()
    $secret = -join ($bytes | ForEach-Object { $_.ToString('x2') })
    $text = [IO.File]::ReadAllText("$PSScriptRoot\.env.example") -replace '(?m)^OTP_HASH_SECRET=.*$', "OTP_HASH_SECRET=$secret"
    [IO.File]::WriteAllText("$PSScriptRoot\.env", $text)
    Write-Host 'Fichier .env cree.' -ForegroundColor Cyan
}

# 3. Construire et demarrer
Write-Host 'Construction et demarrage (quelques minutes la premiere fois)...' -ForegroundColor Cyan
docker compose up --build -d --wait --wait-timeout 120 --remove-orphans
if ($LASTEXITCODE -ne 0) { docker compose logs --tail=60; Fail 'Le demarrage a echoue. Le port 5173, 8000 ou 8001 est peut-etre deja pris.' }

# 4. Attendre le site
$ready = $false
foreach ($i in 1..60) {
    docker compose exec -T web wget -qO /dev/null http://127.0.0.1:5173/api/health *> $null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 1
}
if (-not $ready) { docker compose logs --tail=60; Fail 'Le site ne repond pas. Les journaux ci-dessus indiquent pourquoi.' }

Write-Host 'Appart 3D est pret : http://localhost:5173' -ForegroundColor Green
Write-Host "  Documentation de l'API : http://localhost:8000/docs"
Write-Host '  Back-office Django     : bouton en bas du menu Administration'
if (-not (Select-String -Path .env -Pattern '^SMTP_HOST=.+' -Quiet)) { Write-Host "  Sans SMTP dans .env, le code de connexion s'affiche a l'ecran." }
Write-Host '  Arreter : powershell -ExecutionPolicy Bypass -File start.ps1 stop'
Start-Process 'http://localhost:5173'
