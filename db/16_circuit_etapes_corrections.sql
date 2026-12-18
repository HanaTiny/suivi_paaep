-- =====================================================================
-- suivi_paaep - Correction des etapes des circuits officiels
--   DPE              -> AFF : 11 etapes
--   Terrain communal -> COL : 7 etapes
--   Domaine public   -> DPU : 5 etapes
-- Idempotent : recharge les listes a chaque execution.
-- =====================================================================
SET search_path TO suivi, public;

DELETE FROM suivi.circuit_etape WHERE circuit IN ('AFF', 'COL', 'DPU');

INSERT INTO suivi.circuit_etape (circuit, rang, code, libelle, bloquant_base, bloquant_accel, source) VALUES
('AFF', 1,  'AFF-01', 'Plan régulier',                                                true, true, 'ref_procedures'),
('AFF', 2,  'AFF-02', 'Cautionnement (demande)',                                      true, true, 'ref_procedures'),
('AFF', 3,  'AFF-03', 'Affichage',                                                    true, true, 'ref_procedures'),
('AFF', 4,  'AFF-04', 'CEL',                                                          true, true, 'ref_procedures'),
('AFF', 5,  'AFF-05', 'Avis technique',                                               true, true, 'ref_procedures'),
('AFF', 6,  'AFF-06', 'Décision de principe',                                         true, true, 'ref_procedures'),
('AFF', 7,  'AFF-07', 'Immatriculation / morcellement',                               true, true, 'ref_procedures'),
('AFF', 8,  'AFF-08', 'Bornage',                                                      true, true, 'ref_procedures'),
('AFF', 9,  'AFF-09', 'Transmission dossier pour approbation',                        true, true, 'ref_procedures'),
('AFF', 10, 'AFF-10', 'Approbation arrêté d''affectation',                            true, true, 'ref_procedures'),
('AFF', 11, 'AFF-11', 'Enregistrement',                                               true, true, 'ref_procedures');

INSERT INTO suivi.circuit_etape (circuit, rang, code, libelle, bloquant_base, bloquant_accel, source) VALUES
('COL', 1, 'COL-01', 'Délibération communale',                                        true, true, 'ref_procedures'),
('COL', 2, 'COL-02', 'Arrêté communal',                                               true, true, 'ref_procedures'),
('COL', 3, 'COL-03', 'Autorisation de morcellement SRAT',                             true, true, 'ref_procedures'),
('COL', 4, 'COL-04', 'Transmission pour acceptation donation MATSF',                  true, true, 'ref_procedures'),
('COL', 5, 'COL-05', 'Acte portant acceptation don',                                  true, true, 'ref_procedures'),
('COL', 6, 'COL-06', 'Inscription acte d''acceptation au Livre Foncier',              true, true, 'ref_procedures'),
('COL', 7, 'COL-07', 'CISJ',                                                          true, true, 'ref_procedures');

INSERT INTO suivi.circuit_etape (circuit, rang, code, libelle, bloquant_base, bloquant_accel, source) VALUES
('DPU', 1, 'DPU-01', 'Bornage',                                                       true, true, 'ref_procedures'),
('DPU', 2, 'DPU-02', 'Transmission dossier de demande de transfert de gestion MATSF', true, true, 'ref_procedures'),
('DPU', 3, 'DPU-03', 'Arrêté de transfert de gestion',                                true, true, 'ref_procedures'),
('DPU', 4, 'DPU-04', 'Enregistrement',                                                true, true, 'ref_procedures'),
('DPU', 5, 'DPU-05', 'Inscription livre foncier / PLOF',                              true, true, 'ref_procedures');

-- Regenere les etapes des parcelles AFF / COL / DPU qui ont deja un tableau
-- d'etapes mais n'ont encore fait l'objet d'aucune saisie (aucun statut
-- modifie, aucune date, aucune sous-action). Les parcelles sans etapes
-- seront generees a l'ouverture ; les indicateurs importes (etape actuelle,
-- % avancement) ne sont pas modifies.
DO $$
DECLARE
    p RECORD;
BEGIN
    FOR p IN
        SELECT id, circuit FROM suivi.parcelle_pap
        WHERE circuit IN ('AFF', 'COL', 'DPU')
          AND EXISTS (SELECT 1 FROM suivi.parcelle_etape e WHERE e.parcelle_id = parcelle_pap.id)
    LOOP
        IF EXISTS (
            SELECT 1 FROM suivi.parcelle_etape
            WHERE parcelle_id = p.id
              AND (parent_id IS NOT NULL OR statut <> 'a_initier'
                   OR date_prevue IS NOT NULL OR date_realisation IS NOT NULL)
        ) THEN
            CONTINUE;
        END IF;

        DELETE FROM suivi.parcelle_etape WHERE parcelle_id = p.id;

        INSERT INTO suivi.parcelle_etape
            (parcelle_id, rang, code, libelle, statut, responsable, reference_source, ordre)
        SELECT p.id, c.rang, c.code, c.libelle, 'a_initier', c.responsable, c.reference, COALESCE(c.rang, 0)
        FROM suivi.circuit_etape c
        WHERE c.circuit = p.circuit
        ORDER BY c.rang;
    END LOOP;
END $$;
