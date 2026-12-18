-- =====================================================================
-- suivi_paaep - Passage du dossier EXP (expropriation) au dossier DPE
-- (circuit AFF) apres "Situation de payement PAP" (EXP-11).
-- Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

-- 1. Fin du circuit EXP a l'etape 11.
DELETE FROM suivi.circuit_etape
WHERE circuit = 'EXP' AND rang >= 12;

-- 2. Table de transition entre circuits.
CREATE TABLE IF NOT EXISTS suivi.circuit_transition (
    id           serial PRIMARY KEY,
    circuit_from varchar(20)  NOT NULL,
    after_code   varchar(120) NOT NULL,
    circuit_to   varchar(20)  NOT NULL,
    libelle      varchar(255),
    UNIQUE (circuit_from)
);

DELETE FROM suivi.circuit_transition WHERE circuit_from = 'EXP';
INSERT INTO suivi.circuit_transition (circuit_from, after_code, circuit_to, libelle) VALUES
('EXP', 'EXP-11', 'AFF', 'Dossier DPE (affectation)');

-- 3. Chaque etape connait son circuit (phase).
ALTER TABLE suivi.parcelle_etape ADD COLUMN IF NOT EXISTS circuit varchar(20);

UPDATE suivi.parcelle_etape e
SET circuit = p.circuit
FROM suivi.parcelle_pap p
WHERE p.id = e.parcelle_id
  AND e.circuit IS NULL;

-- 4. Supprime les anciennes etapes DPE recopiees dans EXP (non renseignees).
DELETE FROM suivi.parcelle_etape e
USING suivi.parcelle_pap p
WHERE p.id = e.parcelle_id
  AND p.circuit = 'EXP'
  AND e.code IN ('EXP-12', 'EXP-13', 'EXP-14', 'EXP-15', 'EXP-16', 'EXP-17', 'EXP-18', 'EXP-19')
  AND e.statut = 'a_initier'
  AND e.date_prevue IS NULL
  AND e.date_realisation IS NULL;

-- 5. Recalcule l'avancement des parcelles EXP concernees.
UPDATE suivi.parcelle_pap p
SET pct_avancement = (
        SELECT CASE WHEN count(*) = 0 THEN 0
                    ELSE round(100.0 * count(*) FILTER (WHERE statut = 'termine') / count(*), 2)
               END
        FROM suivi.parcelle_etape e
        WHERE e.parcelle_id = p.id AND e.parent_id IS NULL
    ),
    etape_actuelle = COALESCE(
        (
            SELECT (COALESCE(e.code || ' ', '') || e.libelle)
            FROM suivi.parcelle_etape e
            WHERE e.parcelle_id = p.id AND e.parent_id IS NULL
              AND e.statut NOT IN ('termine', 'abandonne')
            ORDER BY e.ordre, e.id
            LIMIT 1
        ),
        (
            SELECT (COALESCE(e.code || ' ', '') || e.libelle)
            FROM suivi.parcelle_etape e
            WHERE e.parcelle_id = p.id AND e.parent_id IS NULL
            ORDER BY e.ordre DESC, e.id DESC
            LIMIT 1
        )
    )
WHERE p.circuit = 'EXP';
