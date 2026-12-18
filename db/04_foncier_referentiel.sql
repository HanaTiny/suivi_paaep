-- =====================================================================
-- suivi_paaep - Evolution "Suivi foncier" (parcelles / PAP / referentiels)
-- Migration idempotente : peut etre relancee sans erreur.
-- Modele cible (fichiers PAAEP_Suivi_Foncier_* et PAAEP_Simulation_*) :
--   Site (actes collectifs) > Parcelle (statut juridique -> nature -> circuit)
--   > PAP (personnes affectees). Le DAO ne porte AUCUN statut foncier.
-- =====================================================================
SET search_path TO suivi, public;

-- ---------------------------------------------------------------------
-- A. REFERENTIEL : statut juridique -> nature du bien -> circuit
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.ref_statut_juridique (
    id             serial PRIMARY KEY,
    statut         varchar(120) NOT NULL UNIQUE,
    nature_bien    varchar(80)  NOT NULL,
    circuit        varchar(20)  NOT NULL,
    ordre          integer      DEFAULT 0
);

-- ---------------------------------------------------------------------
-- B. REFERENTIEL : etapes par circuit (rang, delais, caractere bloquant)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.circuit_etape (
    id                 serial PRIMARY KEY,
    circuit            varchar(20)  NOT NULL,
    rang               integer      NOT NULL,
    code               varchar(120) NOT NULL,
    libelle            varchar(255) NOT NULL,
    pct_avancement     numeric(6,4),
    duree_jours_base   integer,
    duree_jours_accel  integer,
    bloquant_base      boolean      DEFAULT true,
    bloquant_accel     boolean      DEFAULT true,
    responsable        varchar(120),
    reference          varchar(255),
    source             varchar(30)  NOT NULL DEFAULT 'ref_procedures',
    UNIQUE (circuit, rang, source)
);
CREATE INDEX IF NOT EXISTS idx_circuit_etape_circuit ON suivi.circuit_etape(circuit);

-- ---------------------------------------------------------------------
-- C. VIGILANCE (points de vigilance / actions)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.vigilance (
    id          serial PRIMARY KEY,
    ordre       integer,
    criticite   varchar(30),
    constat     text,
    risque      text,
    action      text,
    piece       varchar(255),
    acteur      varchar(180),
    source_file varchar(255)
);

-- ---------------------------------------------------------------------
-- D. SITE : enrichissement (identification, actes collectifs, pilotage)
-- ---------------------------------------------------------------------
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS code                    varchar(50);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS composante              varchar(80);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS enjeu_foncier           varchar(30);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS date_besoin_liberation  date;
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS statut_pr               varchar(120);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS date_butoir             date;
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS dup_reference           varchar(255);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS cessibilite_reference   varchar(255);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS cae_reference           varchar(255);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS alerte                  varchar(60);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS responsable             varchar(120);
ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS observations_blocages   text;
CREATE UNIQUE INDEX IF NOT EXISTS uq_site_code ON suivi.site(code) WHERE code IS NOT NULL;

-- ---------------------------------------------------------------------
-- E. PARCELLE : statut juridique, situation, superficies, procedure
-- ---------------------------------------------------------------------
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS code_parcelle            varchar(50);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS nom_propriete            varchar(255);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS localisation             varchar(255);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS statut_juridique         varchar(120);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS nature_bien              varchar(80);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS circuit                  varchar(20);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS date_csj                 date;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS charges_inscriptions     text;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS concordance_csj          varchar(120);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS anomalie_documentaire    varchar(120);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS reconstitution           varchar(120);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS superficie_projet_m2     numeric(18,2);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS pct_emprise              numeric(8,4);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS type_emprise             varchar(40);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS reliquat_viable          varchar(120);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS ouvrage                  varchar(255);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS mises_en_valeur          text;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS nb_pap                   integer DEFAULT 0;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS etape_actuelle           varchar(255);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS rang_acquis              integer;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS pct_avancement           numeric(6,2);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS date_etape               date;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS prochaine_action         text;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS responsable              varchar(120);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS echeance                 date;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS liberation_projetee_base date;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS liberation_projetee_accel date;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS date_liberation_effective date;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS alerte_dup               varchar(120);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS points_vigilance         text;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS niveau_risque            varchar(30);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS observations             text;
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS source_file              varchar(255);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS source_statut            varchar(255);
CREATE UNIQUE INDEX IF NOT EXISTS uq_parcelle_code ON suivi.parcelle_pap(code_parcelle) WHERE code_parcelle IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_parcelle_statut ON suivi.parcelle_pap(statut_juridique);
CREATE INDEX IF NOT EXISTS idx_parcelle_circuit ON suivi.parcelle_pap(circuit);

-- ---------------------------------------------------------------------
-- F. PAP : personnes affectees (une ligne par PAP x parcelle)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suivi.pap (
    id                     serial PRIMARY KEY,
    code_pap               varchar(50),
    parcelle_id            integer REFERENCES suivi.parcelle_pap(id) ON DELETE CASCADE,
    nom                    varchar(255) NOT NULL,
    qualite                varchar(120),
    inscrit_csj            varchar(30),
    pieces_justificatives  text,
    categorie_nes5         varchar(120),
    vulnerable             varchar(60),
    motif_vulnerabilite    varchar(255),
    terrain_perdu_m2       numeric(18,2),
    bati                   text,
    cultures_arbres        text,
    perte_revenus          text,
    indemnite_cae          numeric(18,2),
    complement_pr          numeric(18,2),
    assistance_prms        numeric(18,2),
    total                  numeric(18,2),
    accord_pv_date         date,
    dossier_paiement       varchar(60),
    transmis_tresor        date,
    paiement_effectif      date,
    mode_paiement          varchar(80),
    numero_plainte         varchar(80),
    statut_plainte         varchar(80),
    liberation_date        date,
    observations           text,
    source_file            varchar(255),
    created_at             timestamptz DEFAULT now(),
    updated_at             timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_pap_parcelle ON suivi.pap(parcelle_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_pap_code ON suivi.pap(code_pap) WHERE code_pap IS NOT NULL;

-- ---------------------------------------------------------------------
-- G. VUE : indicateurs parcelles (nb PAP, avancement circuit, libération)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW suivi.v_parcelle_indicateurs AS
SELECT
    p.id                                        AS parcelle_id,
    p.code_parcelle,
    p.site_id,
    p.statut_juridique,
    p.circuit,
    p.etape_actuelle,
    p.pct_avancement,
    p.superficie_projet_m2,
    p.date_liberation_effective,
    (SELECT count(*) FROM suivi.pap a WHERE a.parcelle_id = p.id) AS nb_pap,
    (SELECT count(*) FROM suivi.pap a WHERE a.parcelle_id = p.id AND a.paiement_effectif IS NOT NULL) AS nb_pap_payees,
    (SELECT count(*) FROM suivi.pap a WHERE a.parcelle_id = p.id AND a.vulnerable IN ('Oui','À vérifier','A verifier')) AS nb_pap_vulnerables
FROM suivi.parcelle_pap p;
