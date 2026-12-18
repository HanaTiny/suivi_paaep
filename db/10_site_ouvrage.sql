-- =====================================================================
-- suivi_paaep - Site : ouvrage(s) associe(s)
-- Champ libre (ex. "Station de traitement", "Forages S3/S5"...).
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS ouvrage varchar(255);
