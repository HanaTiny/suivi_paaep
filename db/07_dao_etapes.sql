-- =====================================================================
-- suivi_paaep - Etapes / Actions / Sous-actions d'un DAO
-- Table auto-referencee : parent_id NULL = etape/action, sinon sous-action.
-- Independant du statut des PAP. Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

CREATE TABLE IF NOT EXISTS suivi.dao_etape (
    id                serial PRIMARY KEY,
    dao_id            integer NOT NULL REFERENCES suivi.dao(id) ON DELETE CASCADE,
    parent_id         integer REFERENCES suivi.dao_etape(id) ON DELETE CASCADE,
    code              varchar(50),
    libelle           varchar(255) NOT NULL,
    description       text,
    volet             varchar(80),
    resultat_attendu  varchar(255),
    responsable       varchar(150),
    priorite          varchar(20) DEFAULT 'Normale',
    statut            varchar(20) DEFAULT 'a_initier',
    situation         text,
    observations      text,
    date_echeance     date,
    date_realisation  date,
    reference_source  varchar(255),
    ordre             integer DEFAULT 0,
    created_at        timestamptz DEFAULT now(),
    updated_at        timestamptz DEFAULT now()
);

ALTER TABLE suivi.dao_etape ADD COLUMN IF NOT EXISTS situation    text;
ALTER TABLE suivi.dao_etape ADD COLUMN IF NOT EXISTS observations text;

CREATE INDEX IF NOT EXISTS idx_dao_etape_dao    ON suivi.dao_etape(dao_id);
CREATE INDEX IF NOT EXISTS idx_dao_etape_parent ON suivi.dao_etape(parent_id);

-- Vue d'avancement : part des sous-actions terminees par etape
CREATE OR REPLACE VIEW suivi.v_dao_etape_avancement AS
SELECT
    e.id                       AS etape_id,
    e.dao_id,
    e.parent_id,
    count(c.id)                AS nb_sous_actions,
    count(c.id) FILTER (WHERE c.statut = 'termine') AS nb_terminees,
    CASE WHEN count(c.id) = 0 THEN NULL
         ELSE round(100.0 * count(c.id) FILTER (WHERE c.statut = 'termine') / count(c.id), 1)
    END                        AS pct_avancement
FROM suivi.dao_etape e
LEFT JOIN suivi.dao_etape c ON c.parent_id = e.id
GROUP BY e.id, e.dao_id, e.parent_id;
