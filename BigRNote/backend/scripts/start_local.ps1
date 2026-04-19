$ErrorActionPreference = "Stop"

param(
    [switch]$CheckServices
)

$backendRoot = Split-Path -Parent $PSScriptRoot
$envExample = Join-Path $backendRoot ".env.example"
$envFile = Join-Path $backendRoot ".env"
$venvPython = Join-Path $backendRoot ".venv\Scripts\python.exe"
$venvUvicorn = Join-Path $backendRoot ".venv\Scripts\uvicorn.exe"

Write-Host "BigRNote backend local startup" -ForegroundColor Green

if (-not (Test-Path $envFile)) {
    Copy-Item $envExample $envFile
    Write-Host ".env was missing, created from .env.example" -ForegroundColor Yellow
    Write-Host "Fill in MINIMAX_API_KEY, DATA_API_KEY and DATA_API_URL before starting." -ForegroundColor Yellow
}

Push-Location $backendRoot
try {
    if (-not (Test-Path $venvPython)) {
        Write-Host "Virtual environment is missing. Create .venv and install requirements first." -ForegroundColor Red
        exit 1
    }

    $preflightArgs = @(".\scripts\preflight.py", "--include-extended-imports")
    if ($CheckServices) {
        $preflightArgs += "--check-services"
    }

    & $venvPython @preflightArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Preflight failed. Fix the checks above before starting uvicorn." -ForegroundColor Red
        exit $LASTEXITCODE
    }

    Write-Host "Preflight passed. Starting uvicorn..." -ForegroundColor Green
    & $venvUvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
}
finally {
    Pop-Location
}
