-- =====================================================================
-- suivi_paaep - Circuit EXP : ajout de l'etape "Notification PAPS"
-- avant l'ordonnance d'expropriation (nouvelle etape 8, le reste decale).
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

DELETE FROM suivi.circuit_etape WHERE circuit = 'EXP';

INSERT INTO suivi.circuit_etape (circuit, rang, code, libelle, bloquant_base, bloquant_accel, source) VALUES
('EXP', 1,  'EXP-01', 'Arrêté commodo incommodo',                                   true, true, 'ref_procedures'),
('EXP', 2,  'EXP-02', 'DUP',                                                         true, true, 'ref_procedures'),
('EXP', 3,  'EXP-03', 'EP/PP',                                                       true, true, 'ref_procedures'),
('EXP', 4,  'EXP-04', 'Arrêté de cessibilité',                                       true, true, 'ref_procedures'),
('EXP', 5,  'EXP-05', 'CAE',                                                         true, true, 'ref_procedures'),
('EXP', 6,  'EXP-06', 'Visa et approbation État des sommes',                         true, true, 'ref_procedures'),
('EXP', 7,  'EXP-07', 'Consignation',                                                true, true, 'ref_procedures'),
('EXP', 8,  'EXP-08', 'Notification PAPS',                                           true, true, 'ref_procedures'),
('EXP', 9,  'EXP-09', 'Ordonnance d''Expropriation et libération d''emprise',        true, true, 'ref_procedures'),
('EXP', 10, 'EXP-10', 'Inscription Ordonnance : CISJ AAE',                           true, true, 'ref_procedures'),
('EXP', 11, 'EXP-11', 'Situation de payement PAP',                                   true, true, 'ref_procedures');

-- Regenere les tableaux d'etapes EXP deja existants mais sans aucune saisie.
DO $$
DECLARE
    p RECORD;
BEGIN
    FOR p IN
        SELECT id, circuit FROM suivi.parcelle_pap
        WHERE circuit = 'EXP'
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

-- Parcelles dont le tableau d'etapes est deja renseigne : insere la nouvelle
-- etape sans perdre les statuts / dates (decalage des rangs suivants).
DO $$
DECLARE
    p RECORD;
BEGIN
    FOR p IN
        SELECT DISTINCT e.parcelle_id
        FROM suivi.parcelle_etape e
        JOIN suivi.parcelle_pap pp ON pp.id = e.parcelle_id
        WHERE pp.circuit = 'EXP'
          AND NOT EXISTS (
              SELECT 1 FROM suivi.parcelle_etape x
              WHERE x.parcelle_id = e.parcelle_id AND x.libelle = 'Notification PAPS'
          )
    LOOP
        UPDATE suivi.parcelle_etape
        SET rang = rang + 1,
            ordre = ordre + 1,
            code = CASE
                WHEN code ~ '^EXP-[0-9]+$'
                THEN 'EXP-' || lpad(((substring(code from 5))::int + 1)::text, 2, '0')
                ELSE code
            END
        WHERE parcelle_id = p.parcelle_id AND rang >= 8;

        INSERT INTO suivi.parcelle_etape
            (parcelle_id, rang, code, libelle, statut, ordre)
        VALUES (p.parcelle_id, 8, 'EXP-08', 'Notification PAPS', 'a_initier', 8);
    END LOOP;
END $$;
