-- =====================================================================
-- suivi_paaep - Tableau des etapes propres a une parcelle
-- Genere automatiquement depuis suivi.circuit_etape selon le circuit
-- du statut juridique de la parcelle. Auto-referencee (parent_id) pour
-- permettre des sous-actions (etape = action, sous-action = enfant).
-- Distinct de suivi.site_etape ("Suivi des etapes hors regle statut").
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

CREATE TABLE IF NOT EXISTS suivi.parcelle_etape (
    id                serial PRIMARY KEY,
    parcelle_id       integer NOT NULL REFERENCES suivi.parcelle_pap(id) ON DELETE CASCADE,
    parent_id         integer REFERENCES suivi.parcelle_etape(id) ON DELETE CASCADE,
    rang              integer,
    code              varchar(50),
    libelle           varchar(255) NOT NULL,
    statut            varchar(30) NOT NULL DEFAULT 'a_initier',
    responsable       varchar(150),
    reference_source  varchar(255),
    date_prevue       date,
    date_realisation  date,
    commentaire       text,
    ordre             integer DEFAULT 0,
    created_at        timestamptz DEFAULT now(),
    updated_at        timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_parcelle_etape_parcelle ON suivi.parcelle_etape(parcelle_id);
CREATE INDEX IF NOT EXISTS idx_parcelle_etape_parent   ON suivi.parcelle_etape(parent_id);

-- Vue d'avancement : part des sous-actions terminees par etape
CREATE OR REPLACE VIEW suivi.v_parcelle_etape_avancement AS
SELECT
    e.id                       AS etape_id,
    e.parcelle_id,
    e.parent_id,
    count(c.id)                AS nb_sous_actions,
    count(c.id) FILTER (WHERE c.statut = 'termine') AS nb_terminees
FROM suivi.parcelle_etape e
LEFT JOIN suivi.parcelle_etape c ON c.parent_id = e.id
GROUP BY e.id, e.parcelle_id, e.parent_id;
