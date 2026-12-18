# Sobe backend (porta 8000) e frontend (porta 5173), cada um na sua janela, e abre o navegador.
# Uso: powershell -ExecutionPolicy Bypass -File .\start.ps1   [-NoBrowser]
param([switch]$NoBrowser)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

$venvPy = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) { throw "Backend nao instalado. Rode antes: .\setup.ps1" }
if (-not (Test-Path (Join-Path $root "frontend\node_modules"))) { throw "Frontend nao instalado. Rode antes: .\setup.ps1" }
if (-not (Test-Path (Join-Path $root ".env"))) { Write-Host "Aviso: falta o arquivo .env (copie .env.example e coloque a GEMINI_API_KEY)." -ForegroundColor Yellow }

function Test-Port($port) {
    $c = New-Object Net.Sockets.TcpClient
    try {
        $ar = $c.BeginConnect("127.0.0.1", $port, $null, $null)
        if (-not $ar.AsyncWaitHandle.WaitOne(500)) { return $false }
        $c.EndConnect($ar); return $true
    } catch { return $false } finally { $c.Close() }
}

if (Test-Port 8000) {
    Write-Host "Porta 8000 ja esta em uso: o backend ja deve estar rodando." -ForegroundColor Yellow
} else {
    $backendCmd = "`$Host.UI.RawUI.WindowTitle='job-matcher backend'; Set-Location '$root\backend'; & '$venvPy' -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
    Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $backendCmd | Out-Null
}
if (Test-Port 5173) {
    Write-Host "Porta 5173 ja esta em uso: o frontend ja deve estar rodando." -ForegroundColor Yellow
} else {
    $frontendCmd = "`$Host.UI.RawUI.WindowTitle='job-matcher frontend'; `$env:Path='$env:Path'; Set-Location '$root\frontend'; npm run dev"
    Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $frontendCmd | Out-Null
}

Write-Host "Aguardando o backend e o frontend subirem..."
$ok = $false
for ($i = 0; $i -lt 60; $i++) {
    if ((Test-Port 8000) -and (Test-Port 5173)) { $ok = $true; break }
    Start-Sleep -Seconds 1
}
if (-not $ok) { throw "Nao subiu em 60 s. Veja as janelas 'job-matcher backend' e 'job-matcher frontend'." }
try {
    $h = Invoke-RestMethod http://127.0.0.1:8000/api/health -TimeoutSec 10
    Write-Host "Backend OK. Chave do Gemini configurada: $($h.gemini_key_configured). Modelo: $($h.gemini_model)" -ForegroundColor Green
} catch { Write-Host "Backend respondeu com erro: $_" -ForegroundColor Red }
Write-Host "Frontend: http://127.0.0.1:5173" -ForegroundColor Green
if (-not $NoBrowser) { Start-Process "http://127.0.0.1:5173" }
Write-Host "Para parar, feche as duas janelas."
