-- =====================================================================
-- suivi_paaep - Etapes de procedure (source : Documents sources/Procedure.ods)
-- Remplace les etapes des circuits EXP / AFF / DPU / COL par la procedure
-- decrite dans le fichier ODS (referentiel officiel). ADET inchange.
--   PPT (DUP)        -> EXP  (expropriation)
--   DPE              -> AFF  (DPE titre au nom de l'Etat)
--   Domaine public   -> DPU
--   Terrain communal -> COL  (propriete de collectivite)
-- Idempotent : recharge la liste a chaque execution.
-- =====================================================================
SET search_path TO suivi, public;

DELETE FROM suivi.circuit_etape WHERE circuit IN ('EXP', 'AFF', 'DPU', 'COL');

-- PPT (DUP) -> EXP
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

-- DPE -> AFF
INSERT INTO suivi.circuit_etape (circuit, rang, code, libelle, bloquant_base, bloquant_accel, source) VALUES
('AFF', 1,  'AFF-01', 'Plan régulier',                                                    true, true, 'ref_procedures'),
('AFF', 2,  'AFF-02', 'Cautionnement (demande)',                                          true, true, 'ref_procedures'),
('AFF', 3,  'AFF-03', 'Affichage',                                                        true, true, 'ref_procedures'),
('AFF', 4,  'AFF-04', 'CEL',                                                              true, true, 'ref_procedures'),
('AFF', 5,  'AFF-05', 'Avis technique',                                                   true, true, 'ref_procedures'),
('AFF', 6,  'AFF-06', 'Décision de principe',                                             true, true, 'ref_procedures'),
('AFF', 7,  'AFF-07', 'Immatriculation / morcellement',                                   true, true, 'ref_procedures'),
('AFF', 8,  'AFF-08', 'Bornage',                                                          true, true, 'ref_procedures'),
('AFF', 9,  'AFF-09', 'Transmission dossier pour approbation',                            true, true, 'ref_procedures'),
('AFF', 10, 'AFF-10', 'Approbation arrêté d''affectation',                                true, true, 'ref_procedures'),
('AFF', 11, 'AFF-11', 'Enregistrement',                                                   true, true, 'ref_procedures');

-- Domaine public -> DPU
INSERT INTO suivi.circuit_etape (circuit, rang, code, libelle, bloquant_base, bloquant_accel, source) VALUES
('DPU', 1, 'DPU-01', 'Bornage',                                                           true, true, 'ref_procedures'),
('DPU', 2, 'DPU-02', 'Transmission dossier de demande de transfert de gestion MATSF',     true, true, 'ref_procedures'),
('DPU', 3, 'DPU-03', 'Arrêté de transfert de gestion',                                    true, true, 'ref_procedures'),
('DPU', 4, 'DPU-04', 'Enregistrement',                                                    true, true, 'ref_procedures'),
('DPU', 5, 'DPU-05', 'Inscription livre foncier / PLOF',                                  true, true, 'ref_procedures');

-- Terrain communal -> COL
INSERT INTO suivi.circuit_etape (circuit, rang, code, libelle, bloquant_base, bloquant_accel, source) VALUES
('COL', 1, 'COL-01', 'Délibération communale',                                            true, true, 'ref_procedures'),
('COL', 2, 'COL-02', 'Arrêté communal',                                                   true, true, 'ref_procedures'),
('COL', 3, 'COL-03', 'Autorisation de morcellement SRAT',                                 true, true, 'ref_procedures'),
('COL', 4, 'COL-04', 'Transmission pour acceptation donation MATSF',                      true, true, 'ref_procedures'),
('COL', 5, 'COL-05', 'Acte portant acceptation don',                                      true, true, 'ref_procedures'),
('COL', 6, 'COL-06', 'Inscription acte d''acceptation au Livre Foncier',                  true, true, 'ref_procedures'),
('COL', 7, 'COL-07', 'CISJ',                                                              true, true, 'ref_procedures');
