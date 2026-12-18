# =====================================================================
# suivi_paaep - Initialisation de la base de donnees
# Cree la base suivi_paaep sur PostgreSQL 15 (port 5433), le schema,
# copie le referentiel region/district/commune depuis "reforme" et
# charge les modeles de procedures.
#
# Usage :
#   .\scripts\init_db.ps1
#   .\scripts\init_db.ps1 -PgPassword "monMotDePasse" -Port 5433
# =====================================================================
param(
    [string]$PgHost = "localhost",
    [int]$Port = 5433,
    [string]$PgUser = "postgres",
    [string]$PgPassword = "postgres",
    [string]$Psql = "C:\Program Files\PostgreSQL\15\bin\psql.exe"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$env:PGPASSWORD = $PgPassword

if (-not (Test-Path -LiteralPath $Psql)) {
    throw "psql introuvable : $Psql (precisez -Psql)."
}

function Invoke-Psql {
    param([string]$Database, [string[]]$Args)
    & $Psql -h $PgHost -p $Port -U $PgUser -w -d $Database @Args
    if ($LASTEXITCODE -ne 0) { throw "Echec psql (db=$Database)" }
}

Write-Host "1/20 - Creation de la base suivi_paaep (si absente)..."
$exists = & $Psql -h $PgHost -p $Port -U $PgUser -w -d postgres -t -c "SELECT 1 FROM pg_database WHERE datname='suivi_paaep';"
if (-not ($exists -match "1")) {
    Invoke-Psql -Database "postgres" -Args @("-c", "CREATE DATABASE suivi_paaep WITH ENCODING 'UTF8' TEMPLATE template0;")
} else {
    Write-Host "   base deja presente."
}

Write-Host "2/20 - Creation du schema applicatif..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\01_schema.sql")

Write-Host "3/20 - Copie du referentiel geographique (reforme.outils_reforme)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "pgpass=$PgPassword", "-f", "$root\db\02_referentiel.sql")

Write-Host "4/20 - Chargement des modeles de procedures..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\03_seed_procedures.sql")

Write-Host "5/20 - Foncier : referentiels, parcelles, PAP (migration idempotente)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\04_foncier_referentiel.sql")

Write-Host "6/20 - Foncier : seed des referentiels (statuts, circuits, vigilance)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\05_seed_foncier.sql")

Write-Host "7/20 - DAO : duree des travaux normalisee (mois)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\06_dao_duree_mois.sql")

Write-Host "8/20 - DAO : etapes / actions / sous-actions..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\07_dao_etapes.sql")

Write-Host "9/20 - Parcelle : rattachement au DAO concerne..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\08_parcelle_dao.sql")

Write-Host "10/20 - DAO : lots et rattachement d'un lot a un site..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\09_dao_lot.sql")

Write-Host "11/20 - Site : ouvrage(s) associe(s)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\10_site_ouvrage.sql")

Write-Host "12/20 - Parcelle : localisation (region/district/commune/fokontany)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\11_parcelle_localisation.sql")

Write-Host "13/20 - Parcelle : tableau des etapes (selon le circuit du statut)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\12_parcelle_etape.sql")

Write-Host "14/20 - Etapes de procedure (source Procedure.ods)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\13_seed_procedure_etapes.sql")

Write-Host "15/20 - Site : justification de la date de besoin..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\14_site_justification_date_besoin.sql")

Write-Host "16/20 - Parcelle : nature du bien (foncier / non foncier)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\15_nature_bien.sql")

Write-Host "17/20 - Circuits : correction des etapes DPE / Terrain communal / Domaine public..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\16_circuit_etapes_corrections.sql")

Write-Host "18/20 - Circuit EXP : ajout de l'etape Notification PAPS..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\17_exp_notification_paps.sql")

Write-Host "19/20 - Circuit EXP : sous-etapes de Situation de payement PAP..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\18_sous_etapes_exp_payement.sql")

Write-Host "20/20 - Circuit EXP : passage au dossier DPE (AFF)..."
Invoke-Psql -Database "suivi_paaep" -Args @("-v", "ON_ERROR_STOP=1", "-f", "$root\db\19_exp_vers_dpe.sql")

Write-Host ""
Write-Host "Base suivi_paaep initialisee avec succes." -ForegroundColor Green
Write-Host "Import des donnees (optionnel) : cd backend; .\.venv\Scripts\python.exe -m app.import_foncier"
