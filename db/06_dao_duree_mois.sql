-- =====================================================================
-- suivi_paaep - DAO : duree des travaux normalisee (total en mois)
-- La colonne texte duree_travaux reste la valeur saisie (ex. "2 ans 3 mois").
-- duree_travaux_mois en est la conversion (ex. 27), pour le tri et les calculs.
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

ALTER TABLE suivi.dao ADD COLUMN IF NOT EXISTS duree_travaux_mois integer;
