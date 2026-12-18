# Instala tudo do job-matcher. Uso: powershell -ExecutionPolicy Bypass -File .\setup.ps1
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

function Update-SessionPath {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

function Find-Python {
    $candidates = @()
    if (Get-Command py -ErrorAction SilentlyContinue) { $candidates += , @("py", "-3") }
    $candidates += , @("python")
    foreach ($v in "313", "312", "311") {
        $p = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v\python.exe"
        if (Test-Path $p) { $candidates += , @($p) }
    }
    foreach ($c in $candidates) {
        try {
            $exe = $c[0]; $rest = @($c | Select-Object -Skip 1)
            $ver = & $exe @rest -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
            if ($LASTEXITCODE -eq 0 -and $ver -and [version]$ver -ge [version]"3.11") { return , $c }
        } catch { }
    }
    return $null
}

Write-Host "== job-matcher: setup ==" -ForegroundColor Cyan
Update-SessionPath

$py = Find-Python
if (-not $py) {
    Write-Host "Python 3.11+ nao encontrado. Instalando Python 3.12 pelo winget..." -ForegroundColor Yellow
    winget install --id Python.Python.3.12 -e --scope user --accept-package-agreements --accept-source-agreements
    Update-SessionPath
    $py = Find-Python
    if (-not $py) { throw "Python nao encontrado apos a instalacao. Feche e abra o terminal e rode o setup de novo." }
}
Write-Host "Python: $($py -join ' ')"

if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "Node.js nao encontrado. Instalando Node LTS pelo winget..." -ForegroundColor Yellow
    winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements
    Update-SessionPath
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node nao encontrado apos a instalacao. Feche e abra o terminal e rode o setup de novo." }
}
Write-Host "Node: $(node --version)"

Write-Host "`n-- Backend (ambiente virtual + dependencias) --" -ForegroundColor Cyan
$venvPy = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    $exe = $py[0]; $rest = @($py | Select-Object -Skip 1)
    & $exe @rest -m venv (Join-Path $root "backend\.venv")
    if ($LASTEXITCODE -ne 0) { throw "Falha ao criar o ambiente virtual" }
}
& $venvPy -m pip install --upgrade pip --quiet
& $venvPy -m pip install -r (Join-Path $root "backend\requirements.txt") --quiet
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependencias do backend" }

Write-Host "`n-- Frontend (npm install) --" -ForegroundColor Cyan
Push-Location (Join-Path $root "frontend")
npm install --no-fund --no-audit
$npmExit = $LASTEXITCODE
Pop-Location
if ($npmExit -ne 0) { throw "Falha no npm install" }

New-Item -ItemType Directory -Force (Join-Path $root "data\uploads") | Out-Null
$envFile = Join-Path $root ".env"
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $root ".env.example") $envFile
    Write-Host "`nCriei o arquivo .env. Abra-o e coloque sua GEMINI_API_KEY." -ForegroundColor Yellow
}

Write-Host "`nPronto. Para subir o sistema: powershell -ExecutionPolicy Bypass -File .\start.ps1" -ForegroundColor Green
