# =====================================================================
# suivi_paaep - Demarrage du frontend Vue 3 (Vite)
# =====================================================================
param(
    [int]$Port = 5173
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$frontend = Join-Path $root "frontend"

Push-Location $frontend
try {
    if (-not (Test-Path -LiteralPath (Join-Path $frontend "node_modules"))) {
        Write-Host "Installation des dependances npm..."
        npm install
    }
    Write-Host "Frontend : http://localhost:$Port" -ForegroundColor Green
    npm run dev -- --port $Port
} finally {
    Pop-Location
}
