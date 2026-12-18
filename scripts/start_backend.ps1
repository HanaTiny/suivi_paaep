# =====================================================================
# suivi_paaep - Demarrage du backend FastAPI
# =====================================================================
param(
    [int]$Port = 8001,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$venvPy = Join-Path $backend ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPy)) {
    Write-Host "Creation de l'environnement virtuel..."
    python -m venv (Join-Path $backend ".venv")
    & $venvPy -m pip install --upgrade pip
    & $venvPy -m pip install -r (Join-Path $backend "requirements.txt")
}

$args = @("-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "$Port")
if ($Reload) { $args += "--reload" }

Write-Host "Backend : http://localhost:$Port  (docs : /docs)" -ForegroundColor Green
Push-Location $backend
try {
    & $venvPy @args
} finally {
    Pop-Location
}
