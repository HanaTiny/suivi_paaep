# Suivi Foncier PAAEP

Application legere de suivi **DAO & Foncier** du programme **PAAEP** (alimentation
en eau potable - MEAH / JIRAMA / UGP). Dossier technique : `suivi_paaep`.

- **Backend** : FastAPI (Python) + SQLAlchemy
- **Frontend** : Vue 3 + Vite + Leaflet (cartographie Madagascar / OpenStreetMap)
- **Base de donnees** : PostgreSQL 15 (schema `suivi`)
- **Sans Docker** : execution native Windows

---

## 1. Prerequis

| Outil | Version | Remarque |
|---|---|---|
| Python | 3.11+ | venv cree automatiquement |
| Node.js | 18+ | pour le frontend |
| PostgreSQL | 15 | instance locale (port **5433** dans cet environnement) |

Le referentiel `region / district / commune` est copie depuis la base
**`reforme`** (schema `outils_reforme`) de la meme instance PostgreSQL.

---

## 2. Initialisation de la base

```powershell
.\scripts\init_db.ps1 -PgPassword "votre_mot_de_passe"
```

Ce script :
1. cree la base `suivi_paaep` ;
2. cree le schema applicatif `suivi` (7 objets + securite) ;
3. copie le referentiel geographique depuis `reforme.outils_reforme`
   (region, district, commune) **enrichi des coordonnees WGS84** ;
4. charge les modeles de procedures (DUP, Affectation DPE, Domaine public,
   Terrain communal, Terrain communal donation, Expropriation).

Resultat attendu : `23 regions`, `114 districts`, `1692 communes`.

> Adaptez `-Port` si votre PostgreSQL 15 ecoute sur un autre port.

---

## 3. Lancement

Deux options :

### a) Script tout-en-un
```powershell
.\scripts\start_all.ps1
```

### b) Manuellement
```powershell
# Backend (terminal 1)
.\scripts\start_backend.ps1 -Reload

# Frontend (terminal 2)
.\scripts\start_frontend.ps1
```

- Frontend : http://localhost:5173
- API / documentation : http://localhost:8001/docs

**Compte par defaut** : `admin` / `admin123` (a changer dans `backend/.env`).

---

## 4. Donnees de demonstration (optionnel)

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.seed_demo --reset
```

Charge 8 sites (Grand Tanà + villes secondaires), 6 DAO, des parcelles,
recensements, plaintes et des jalons declenchant des alertes.

---

## 5. Architecture

```
suivi_paaep/
  db/
    01_schema.sql        Schema applicatif (schema suivi)
    02_referentiel.sql   Copie region/district/commune + coordonnees
    03_seed_procedures.sql Modeles d'etapes des procedures
  backend/
    app/
      main.py            Application FastAPI
      config.py          Configuration (.env)
      database.py        Connexion SQLAlchemy
      models.py          Modeles (7 objets + auth)
      schemas.py         Schemas Pydantic
      security.py        JWT + bcrypt
      deps.py            Authentification / roles
      seed.py            Compte administrateur
      seed_demo.py       Donnees de demonstration
      services/          Alertes, audit
      routers/           referentiel, dao, sites, parcelles, etapes,
                         recensements, plaintes, documents, dashboard, carte
  frontend/
    src/
      views/             Login, Dashboard, Carte, DAO, Sites, Alertes, Utilisateurs
      stores/auth.js     Etat d'authentification (Pinia)
      api/client.js      Client HTTP (Axios + JWT)
      router/index.js    Routes + garde d'authentification
  scripts/               init_db, start_backend, start_frontend, start_all
```

### Modele de donnees (schema `suivi`)

```
region ──< district ──< commune
region ──< site >── dao_site >── dao          (relation N:N DAO <-> Site)
site   ──< parcelle_pap
site   ──< site_etape >── procedure_etape_modele >── procedure_type
site   ──< recensement_cel
site   ──< plainte_mgp
*      ──> document_source                    (tracabilite)
app_user, audit_log, parametre                (securite / parametres)
```

Vues de calcul : `v_site_avancement` (pourcentage d'avancement),
`v_alerte` (retard, echeance proche, sans mise a jour).

---

## 6. Principaux points d'API

| Methode | Route | Description |
|---|---|---|
| POST | `/api/auth/login` | Connexion (JWT) |
| GET | `/api/regions` `/api/districts` `/api/communes` | Referentiel geographique |
| GET | `/api/procedures` | Types de procedure + etapes |
| GET/POST/PUT/DELETE | `/api/daos` | CRUD DAO |
| POST/DELETE | `/api/daos/{id}/sites` | Rattacher / detacher un site |
| GET/POST/PUT/DELETE | `/api/sites` | CRUD site |
| POST | `/api/sites/{id}/generer-etapes` | Genere les jalons depuis le modele |
| GET | `/api/sites/geojson` | Sites geo-localises (carte) |
| PUT | `/api/etapes/{id}` | Mise a jour statut / dates d'un jalon |
| GET/POST/PUT/DELETE | `/api/parcelles` `/api/recensements` `/api/plaintes` `/api/documents` | Objets de suivi |
| GET | `/api/alertes` | Alertes automatiques |
| GET | `/api/dashboard/resume` `/api/dashboard/par-dao` | Tableau de bord |
| GET | `/api/carte/regions` `/api/carte/districts` `/api/carte/communes` | Couches carto |

---

## 7. Regles de calcul implementees

| Indicateur | Regle |
|---|---|
| Avancement site (%) | etapes `termine` / etapes hors `bloque|a_verifier|abandonne` |
| Avancement DAO (%) | moyenne des avancements des sites rattaches |
| Alerte retard | `date_realisation IS NULL AND date_prevue < today` |
| Alerte echeance proche | `date_prevue` dans le seuil parametrable (`parametre`) |
| Alerte sans mise a jour | statut `bloque|a_verifier` non modifie depuis X jours |

---

## 8. Suite (V2)

- Import assiste des fichiers Excel/ODS (mapping de colonnes).
- Fiche technique site et rapport hebdomadaire en **export PDF**.
- Pieces jointes (GED) et notifications email.
- Application mobile terrain (saisie CEL / bornage, hors-ligne).
