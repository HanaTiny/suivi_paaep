-- =====================================================================
-- suivi_paaep - Site : justification de la date de besoin de liberation
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

ALTER TABLE suivi.site ADD COLUMN IF NOT EXISTS justification_date_besoin varchar(255);
