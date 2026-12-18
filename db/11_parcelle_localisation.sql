-- =====================================================================
-- suivi_paaep - Parcelle : localisation eclatee (region/district/commune/fokontany)
-- Remplace la localisation en texte libre par des champs distincts.
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS region     varchar(150);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS district   varchar(150);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS commune    varchar(150);
ALTER TABLE suivi.parcelle_pap ADD COLUMN IF NOT EXISTS fokontany  varchar(150);
