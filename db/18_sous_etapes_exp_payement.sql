-- =====================================================================
-- suivi_paaep - Sous-etapes de circuit
-- Remplace "Indemnisation PAP" par "Situation de payement PAP" (EXP-11)
-- avec 3 sous-etapes et leurs champs de saisie. Idempotent.
-- =====================================================================
SET search_path TO suivi, public;

CREATE TABLE IF NOT EXISTS suivi.circuit_sous_etape (
    id           serial PRIMARY KEY,
    circuit      varchar(20)  NOT NULL,
    parent_code  varchar(120) NOT NULL,
    rang         integer      NOT NULL,
    code         varchar(120) NOT NULL,
    libelle      varchar(255) NOT NULL,
    UNIQUE (circuit, parent_code, rang)
);

ALTER TABLE suivi.circuit_sous_etape ADD COLUMN IF NOT EXISTS champ1_label varchar(80);
ALTER TABLE suivi.circuit_sous_etape ADD COLUMN IF NOT EXISTS champ1_type  varchar(10);
ALTER TABLE suivi.circuit_sous_etape ADD COLUMN IF NOT EXISTS champ2_label varchar(80);
ALTER TABLE suivi.circuit_sous_etape ADD COLUMN IF NOT EXISTS champ2_type  varchar(10);

ALTER TABLE suivi.parcelle_etape ADD COLUMN IF NOT EXISTS champ1 varchar(255);
ALTER TABLE suivi.parcelle_etape ADD COLUMN IF NOT EXISTS champ2 text;

DELETE FROM suivi.circuit_sous_etape
WHERE circuit = 'EXP' AND parent_code = 'EXP-11';

INSERT INTO suivi.circuit_sous_etape
    (circuit, parent_code, rang, code, libelle, champ1_label, champ1_type, champ2_label, champ2_type)
VALUES
('EXP', 'EXP-11', 1, 'EXP-11-1', 'Constitution de dossier PAP', 'Inscription', 'text', 'Observation', 'textarea'),
('EXP', 'EXP-11', 2, 'EXP-11-2', 'Date salohy', 'Date salohy', 'date', NULL, NULL),
('EXP', 'EXP-11', 3, 'EXP-11-3', 'Envoi dossier trésor', 'Date', 'date', 'Observation', 'textarea');

UPDATE suivi.circuit_etape
SET libelle = 'Situation de payement PAP'
WHERE circuit = 'EXP' AND code = 'EXP-11';

-- Renomme l'etape deja generee sur les parcelles.
UPDATE suivi.parcelle_etape e
SET libelle = 'Situation de payement PAP'
FROM suivi.parcelle_pap p
WHERE p.id = e.parcelle_id
  AND p.circuit = 'EXP'
  AND e.code = 'EXP-11'
  AND e.parent_id IS NULL;

-- Ajoute les sous-etapes manquantes aux parcelles existantes.
INSERT INTO suivi.parcelle_etape
    (parcelle_id, parent_id, rang, code, libelle, statut, ordre)
SELECT e.parcelle_id, e.id, s.rang, s.code, s.libelle, 'a_initier', s.rang
FROM suivi.parcelle_etape e
JOIN suivi.parcelle_pap p ON p.id = e.parcelle_id AND p.circuit = 'EXP'
JOIN suivi.circuit_sous_etape s ON s.circuit = p.circuit AND s.parent_code = e.code
WHERE e.parent_id IS NULL
  AND NOT EXISTS (
      SELECT 1 FROM suivi.parcelle_etape c
      WHERE c.parent_id = e.id AND c.code = s.code
  );

-- Aligne les libelles des sous-etapes deja presentes.
UPDATE suivi.parcelle_etape c
SET libelle = s.libelle
FROM suivi.circuit_sous_etape s
WHERE c.parent_id IS NOT NULL
  AND c.code = s.code
  AND s.circuit = 'EXP'
  AND c.libelle <> s.libelle;
