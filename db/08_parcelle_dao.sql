-- =====================================================================
-- suivi_paaep - Rattachement d'une parcelle a un DAO
-- Un site peut faire l'objet de plusieurs DAO (relation N:N dao_site).
-- Chaque parcelle peut donc etre rattachee au DAO concerne.
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

ALTER TABLE suivi.parcelle_pap
    ADD COLUMN IF NOT EXISTS dao_id integer REFERENCES suivi.dao(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_parcelle_dao ON suivi.parcelle_pap(dao_id);
