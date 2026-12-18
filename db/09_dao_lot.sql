-- =====================================================================
-- suivi_paaep - Lots d'un DAO et rattachement d'un lot a un site
-- Un DAO peut etre divise en 0..n lots. Chaque lot peut ensuite etre
-- rattache a un site (via dao_site). Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

CREATE TABLE IF NOT EXISTS suivi.dao_lot (
    id          serial PRIMARY KEY,
    dao_id      integer NOT NULL REFERENCES suivi.dao(id) ON DELETE CASCADE,
    numero      varchar(80) NOT NULL,
    libelle     varchar(255),
    ordre       integer DEFAULT 0,
    created_at  timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_dao_lot_dao ON suivi.dao_lot(dao_id);

ALTER TABLE suivi.dao_site
    ADD COLUMN IF NOT EXISTS dao_lot_id integer REFERENCES suivi.dao_lot(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_dao_site_lot ON suivi.dao_site(dao_lot_id);
