-- =====================================================================
-- suivi_paaep - Schema applicatif
-- Base : suivi_paaep (PostgreSQL 15, localhost:5433)
-- Modele inspire du schema o_foncier.suivi_dao (7 objets du cahier des
-- besoins PAAEP) + referentiel region/district/commune (copie de
-- reforme.outils_reforme, enrichi des coordonnees WGS84).
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS suivi;
SET search_path TO suivi, public;

-- ---------------------------------------------------------------------
-- 1. REFERENTIEL GEOGRAPHIQUE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.region (
    id              integer PRIMARY KEY,
    code            varchar(20),
    nom             varchar(255) NOT NULL,
    chef_lieu       varchar(150),
    latitude        double precision,
    longitude       double precision,
    superficie_km2  integer
);

CREATE TABLE IF NOT EXISTS suivi.district (
    id              integer PRIMARY KEY,
    code            varchar(20),
    nom             varchar(255) NOT NULL,
    region_id       integer REFERENCES suivi.region(id),
    latitude        double precision,
    longitude       double precision,
    superficie_km2  integer
);

CREATE TABLE IF NOT EXISTS suivi.commune (
    id              integer PRIMARY KEY,
    code            varchar(20),
    nom             varchar(255) NOT NULL,
    district_id     integer REFERENCES suivi.district(id),
    latitude        double precision,
    longitude       double precision,
    lat_wgs84       double precision,
    lon_wgs84       double precision,
    superficie_km2  integer
);

CREATE INDEX IF NOT EXISTS idx_commune_district ON suivi.commune(district_id);
CREATE INDEX IF NOT EXISTS idx_district_region  ON suivi.district(region_id);

-- ---------------------------------------------------------------------
-- 2. REFERENTIEL PROCEDURES (etapes parametrables)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.procedure_type (
    id          serial PRIMARY KEY,
    code        varchar(50) NOT NULL UNIQUE,
    libelle     varchar(255) NOT NULL,
    description text
);

CREATE TABLE IF NOT EXISTS suivi.procedure_etape_modele (
    id                serial PRIMARY KEY,
    procedure_type_id integer NOT NULL REFERENCES suivi.procedure_type(id) ON DELETE CASCADE,
    ordre             integer NOT NULL,
    code              varchar(80) NOT NULL,
    libelle           varchar(255) NOT NULL
);

-- ---------------------------------------------------------------------
-- 3. DAO (point d'entree du suivi)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.dao (
    id                     serial PRIMARY KEY,
    numero                 varchar(50) NOT NULL,
    intitule               text NOT NULL,
    montant_usd            numeric(14,2),
    type_revue             varchar(30),
    programme              varchar(80),
    zone                   varchar(50),
    code_step              varchar(80),
    date_lancement_prevue  date,
    date_lancement_reelle  date,
    date_remise_offres     date,
    date_signature_contrat date,
    duree_travaux          varchar(80),
    statut_contrat         varchar(50) DEFAULT 'a_lancer',
    created_at             timestamptz DEFAULT now(),
    updated_at             timestamptz DEFAULT now()
);

-- ---------------------------------------------------------------------
-- 4. SITE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.site (
    id                serial PRIMARY KEY,
    nom               varchar(255) NOT NULL,
    zone              varchar(50),
    ville_district    varchar(255),
    region_id         integer REFERENCES suivi.region(id),
    district_id       integer REFERENCES suivi.district(id),
    commune_id        integer REFERENCES suivi.commune(id),
    latitude          double precision,
    longitude         double precision,
    statut_foncier    varchar(80),
    procedure_type_id integer REFERENCES suivi.procedure_type(id),
    nb_parcelles      integer DEFAULT 0,
    surface_totale_m2 numeric(18,2),
    observations      text,
    created_at        timestamptz DEFAULT now(),
    updated_at        timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_site_region   ON suivi.site(region_id);
CREATE INDEX IF NOT EXISTS idx_site_district ON suivi.site(district_id);
CREATE INDEX IF NOT EXISTS idx_site_statut   ON suivi.site(statut_foncier);

-- ---------------------------------------------------------------------
-- 5. ASSOCIATION DAO <-> SITE (N:N, porte les lots)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.dao_site (
    id      serial PRIMARY KEY,
    dao_id  integer NOT NULL REFERENCES suivi.dao(id) ON DELETE CASCADE,
    site_id integer NOT NULL REFERENCES suivi.site(id) ON DELETE CASCADE,
    lot     varchar(80),
    UNIQUE (dao_id, site_id, lot)
);
CREATE INDEX IF NOT EXISTS idx_dao_site_dao  ON suivi.dao_site(dao_id);
CREATE INDEX IF NOT EXISTS idx_dao_site_site ON suivi.dao_site(site_id);

-- ---------------------------------------------------------------------
-- 6. PARCELLE / PAP
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.parcelle_pap (
    id                  serial PRIMARY KEY,
    site_id             integer REFERENCES suivi.site(id) ON DELETE CASCADE,
    numero_ep           varchar(50),
    reference_titre     varchar(255),
    section_localite    varchar(255),
    proprietaire        varchar(255),
    ayant_droit         varchar(255),
    surface_totale_m2   numeric(18,2),
    surface_emprise_m2  numeric(18,2),
    statut              varchar(80),
    montant_indemnisation numeric(18,2),
    statut_paiement     varchar(50),
    qualite_donnee      varchar(30) DEFAULT 'saisie',
    created_at          timestamptz DEFAULT now(),
    updated_at          timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_parcelle_site ON suivi.parcelle_pap(site_id);

-- ---------------------------------------------------------------------
-- 7. ETAPES DU SITE (jalons : date prevue / realisation + statut)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.site_etape (
    id                        serial PRIMARY KEY,
    site_id                   integer REFERENCES suivi.site(id) ON DELETE CASCADE,
    procedure_etape_modele_id integer REFERENCES suivi.procedure_etape_modele(id) ON DELETE SET NULL,
    ordre                     integer NOT NULL,
    libelle                   varchar(255) NOT NULL,
    statut                    varchar(30) NOT NULL DEFAULT 'a_initier',
    date_prevue               date,
    date_realisation          date,
    commentaire               text,
    created_at                timestamptz DEFAULT now(),
    updated_at                timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_etape_site ON suivi.site_etape(site_id);

-- ---------------------------------------------------------------------
-- 8. RECENSEMENT / CEL
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.recensement_cel (
    id                    serial PRIMARY KEY,
    site_id               integer REFERENCES suivi.site(id) ON DELETE CASCADE,
    statut_recensement    varchar(30),
    statut_bornage        varchar(30),
    date_derniere_mission date,
    commentaire           text,
    created_at            timestamptz DEFAULT now(),
    updated_at            timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_cel_site ON suivi.recensement_cel(site_id);

-- ---------------------------------------------------------------------
-- 9. PLAINTE / MGP
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.plainte_mgp (
    id                 serial PRIMARY KEY,
    site_id            integer REFERENCES suivi.site(id) ON DELETE SET NULL,
    objet              text NOT NULL,
    plaignant          varchar(255),
    date_depot         date,
    statut_traitement  varchar(50),
    date_resolution    date,
    commentaire        text,
    created_at         timestamptz DEFAULT now(),
    updated_at         timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_plainte_site ON suivi.plainte_mgp(site_id);

-- ---------------------------------------------------------------------
-- 10. DOCUMENT SOURCE (tracabilite des imports)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.document_source (
    id          serial PRIMARY KEY,
    fichier     varchar(255) NOT NULL,
    onglet      varchar(255),
    date_document date,
    entite      varchar(50),
    entite_id   integer,
    description text,
    created_at  timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_docsrc_entite ON suivi.document_source(entite, entite_id);

-- ---------------------------------------------------------------------
-- 11. UTILISATEURS / ROLES / AUDIT / PARAMETRES
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.app_user (
    id            serial PRIMARY KEY,
    username      varchar(80) NOT NULL UNIQUE,
    password_hash varchar(255) NOT NULL,
    nom_complet   varchar(150),
    email         varchar(150),
    role          varchar(30) NOT NULL DEFAULT 'LECTEUR',
    organisation  varchar(80),
    is_active     boolean NOT NULL DEFAULT true,
    created_at    timestamptz DEFAULT now(),
    last_login    timestamptz
);

CREATE TABLE IF NOT EXISTS suivi.audit_log (
    id         bigserial PRIMARY KEY,
    user_id    integer REFERENCES suivi.app_user(id) ON DELETE SET NULL,
    username   varchar(80),
    action     varchar(30) NOT NULL,
    entite     varchar(50) NOT NULL,
    entite_id  integer,
    details    text,
    created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_audit_entite ON suivi.audit_log(entite, entite_id);

CREATE TABLE IF NOT EXISTS suivi.parametre (
    cle         varchar(80) PRIMARY KEY,
    valeur      varchar(255),
    description text
);

INSERT INTO suivi.parametre (cle, valeur, description) VALUES
    ('seuil_alerte_echeance_jours', '15', 'Nombre de jours avant echeance pour declencher une alerte'),
    ('seuil_alerte_sans_maj_jours', '30', 'Nombre de jours sans mise a jour avant alerte'),
    ('devise', 'USD', 'Devise des montants DAO')
ON CONFLICT (cle) DO NOTHING;

-- ---------------------------------------------------------------------
-- 12. VUES DE CALCUL (avancement, alertes)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW suivi.v_site_avancement AS
SELECT
    s.id                                              AS site_id,
    s.nom,
    count(e.id)                                       AS nb_etapes,
    count(e.id) FILTER (WHERE e.statut = 'termine')   AS nb_etapes_terminees,
    count(e.id) FILTER (WHERE e.statut IN ('bloque','a_verifier','abandonne')) AS nb_etapes_hors_calcul,
    CASE
        WHEN count(e.id) FILTER (WHERE e.statut NOT IN ('bloque','a_verifier','abandonne')) = 0 THEN 0
        ELSE round(
            100.0 * count(e.id) FILTER (WHERE e.statut = 'termine')
            / count(e.id) FILTER (WHERE e.statut NOT IN ('bloque','a_verifier','abandonne')), 1)
    END                                               AS avancement_pct
FROM suivi.site s
LEFT JOIN suivi.site_etape e ON e.site_id = s.id
GROUP BY s.id, s.nom;

CREATE OR REPLACE VIEW suivi.v_alerte AS
SELECT
    e.id         AS etape_id,
    e.site_id,
    s.nom        AS site,
    e.libelle    AS etape,
    e.statut,
    e.date_prevue,
    e.date_realisation,
    CASE
        WHEN e.date_realisation IS NULL AND e.date_prevue IS NOT NULL
             AND e.date_prevue < current_date THEN 'RETARD'
        WHEN e.date_realisation IS NULL AND e.date_prevue IS NOT NULL
             AND e.date_prevue <= current_date + COALESCE((SELECT valeur::int FROM suivi.parametre WHERE cle='seuil_alerte_echeance_jours'), 15)
             THEN 'ECHEANCE_PROCHE'
        WHEN e.statut IN ('bloque','a_verifier')
             AND e.updated_at < now() - (COALESCE((SELECT valeur::int FROM suivi.parametre WHERE cle='seuil_alerte_sans_maj_jours'), 30) || ' days')::interval
             THEN 'SANS_MAJ'
        ELSE NULL
    END          AS type_alerte
FROM suivi.site_etape e
JOIN suivi.site s ON s.id = e.site_id;
