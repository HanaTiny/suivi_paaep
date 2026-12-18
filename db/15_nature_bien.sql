-- =====================================================================
-- suivi_paaep - Nature du bien : seuls le titre, le certificat et le
-- cadastre sont des biens fonciers ; tous les autres statuts sont non
-- fonciers ("À qualifier" reste "À déterminer"). Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

UPDATE suivi.ref_statut_juridique
SET nature_bien = 'Bien foncier'
WHERE statut IN ('Propriété privée titrée', 'Propriété privée certifiée', 'Cadastre');

UPDATE suivi.ref_statut_juridique
SET nature_bien = 'Non foncier'
WHERE statut NOT IN ('Propriété privée titrée', 'Propriété privée certifiée', 'Cadastre')
  AND statut <> 'À qualifier';

UPDATE suivi.parcelle_pap
SET nature_bien = 'Bien foncier'
WHERE statut_juridique IN ('Propriété privée titrée', 'Propriété privée certifiée', 'Cadastre');

UPDATE suivi.parcelle_pap
SET nature_bien = 'À déterminer'
WHERE statut_juridique LIKE 'À qualifier%';

UPDATE suivi.parcelle_pap
SET nature_bien = 'Non foncier'
WHERE statut_juridique IS NOT NULL
  AND statut_juridique <> ''
  AND statut_juridique NOT LIKE 'À qualifier%'
  AND statut_juridique NOT IN ('Propriété privée titrée', 'Propriété privée certifiée', 'Cadastre');
