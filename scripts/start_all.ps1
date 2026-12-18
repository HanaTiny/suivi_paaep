# =====================================================================
# suivi_paaep - Demarre le backend et le frontend dans deux fenetres
# =====================================================================
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Start-Process powershell -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", "$root\scripts\start_backend.ps1")
Start-Sleep -Seconds 3
Start-Process powershell -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", "$root\scripts\start_frontend.ps1")

Write-Host "Backend et frontend demarres dans deux fenetres." -ForegroundColor Green
Write-Host "Ouvrez : http://localhost:5173  (admin / admin123)"
