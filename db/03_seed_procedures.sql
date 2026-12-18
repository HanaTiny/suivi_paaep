-- =====================================================================
-- suivi_paaep - Referentiel des procedures (etapes parametrables)
-- Source : CAHIER_BESOINS_CLIENT_PAAEP_DAO.md section 5 (etapes verifiees)
-- Ajouter une procedure = ajouter des lignes ici, sans changer le schema.
-- =====================================================================
SET search_path TO suivi, public;

TRUNCATE suivi.procedure_etape_modele, suivi.procedure_type RESTART IDENTITY CASCADE;

INSERT INTO suivi.procedure_type (code, libelle, description) VALUES
 ('DUP',                    'DUP (propriete privee titree / PPT)', 'Declaration d''utilite publique pour parcelles titrees'),
 ('AFFECTATION_DPE',        'Affectation (DPE / EM / NINC)',       'Demande d''affectation de terrains domainaux'),
 ('DOMAINE_PUBLIC',         'Domaine public (transfert de gestion)','Transfert de gestion au ministere demandeur'),
 ('TERRAIN_COMMUNAL',       'Terrain communal',                    'Affectation d''un terrain communal'),
 ('TERRAIN_COMMUNAL_DON',   'Terrain communal (donation)',          'Donation MATSF puis affectation MEAH'),
 ('EXPROPRIATION',          'Expropriation (sous-processus)',        'Chaine d''expropriation (Suivi Expro)');

WITH t AS (SELECT id, code FROM suivi.procedure_type)
INSERT INTO suivi.procedure_etape_modele (procedure_type_id, ordre, code, libelle)
SELECT t.id, v.ordre, v.code, v.libelle
FROM t
JOIN (VALUES
 -- DUP -----------------------------------------------------------------
 ('DUP',1,'ouverture_enquete',    'Ouverture enquete commodo et incommodo (affichage realise)'),
 ('DUP',2,'certificats_affichage','Certificats d''affichage et registres de doleances disponibles'),
 ('DUP',3,'transmission_meah',    'Transmission des registres de doleances & certificats d''affichage au MEAH'),
 ('DUP',4,'transmission_mdat',    'Transmission du projet DUP au MDAT pour validation'),
 ('DUP',5,'promulgation_dup',     'Soumission au Conseil des Ministres / Promulgation DUP'),
 ('DUP',6,'ampliation_dup',       'Ampliation DUP par ville'),
 ('DUP',7,'arrete_cessibilite',   'Disponibilite de l''arrete de cessibilite par Commune/systeme'),
 ('DUP',8,'dup_amiable',          'DUP amiable'),
 ('DUP',9,'dup_expropriation',    'DUP expropriation'),
 -- AFFECTATION DPE -----------------------------------------------------
 ('AFFECTATION_DPE',1,'sensibilisation',       'Sensibilisation / information des occupants + PV annoncant le lancement'),
 ('AFFECTATION_DPE',2,'reconnaissance_reperage','Reconnaissance et reperage (obtention du plan regulier)'),
 ('AFFECTATION_DPE',3,'demande_affectation',   'Soumission de la demande d''affectation aux services fonciers'),
 ('AFFECTATION_DPE',4,'bornage',               'Bornage'),
 ('AFFECTATION_DPE',5,'consignation_arrete',   'Consignation + etablissement/transfert du projet d''arrete d''affectation'),
 ('AFFECTATION_DPE',6,'instruction_mdat',      'Instruction des dossiers au MDAT (arrete disponible)'),
 ('AFFECTATION_DPE',7,'inscription_csj',       'Conservation fonciere : inscription de l''acte -> delivrance du CSJ'),
 -- DOMAINE PUBLIC ------------------------------------------------------
 ('DOMAINE_PUBLIC',1,'descente',            'Descente'),
 ('DOMAINE_PUBLIC',2,'plan_regulier',       'Plan regulier'),
 ('DOMAINE_PUBLIC',3,'cautionnement',       'Cautionnement'),
 ('DOMAINE_PUBLIC',4,'cel',                 'CEL'),
 ('DOMAINE_PUBLIC',5,'decision_principe',   'Decision de principe'),
 ('DOMAINE_PUBLIC',6,'immatriculation',     'Immatriculation'),
 ('DOMAINE_PUBLIC',7,'bornage',             'Bornage'),
 ('DOMAINE_PUBLIC',8,'approbation_transfert','Approbation arrete de transfert de gestion au ministere demandeur'),
 -- TERRAIN COMMUNAL ----------------------------------------------------
 ('TERRAIN_COMMUNAL',1,'deliberation_communale','Deliberation communale'),
 ('TERRAIN_COMMUNAL',2,'arrete_communal',       'Arrete communal'),
 ('TERRAIN_COMMUNAL',3,'acceptation_don_matsf', 'Acceptation don MATSF'),
 ('TERRAIN_COMMUNAL',4,'inscription_etat',      'Inscription Etat Malagasy'),
 ('TERRAIN_COMMUNAL',5,'plan_regulier',         'Plan regulier'),
 ('TERRAIN_COMMUNAL',6,'cautionnement',         'Cautionnement'),
 ('TERRAIN_COMMUNAL',7,'cel',                   'CEL'),
 ('TERRAIN_COMMUNAL',8,'avis_technique',        'Avis technique'),
 ('TERRAIN_COMMUNAL',9,'decision_principe',     'Decision de principe'),
 ('TERRAIN_COMMUNAL',10,'immatriculation',      'Immatriculation'),
 ('TERRAIN_COMMUNAL',11,'bornage',              'Bornage'),
 ('TERRAIN_COMMUNAL',12,'approbation_affectation','Approbation arrete d''affectation'),
 -- TERRAIN COMMUNAL DONATION -------------------------------------------
 ('TERRAIN_COMMUNAL_DON',1,'deliberation',          'Deliberation'),
 ('TERRAIN_COMMUNAL_DON',2,'arrete_municipal',      'Arrete municipal'),
 ('TERRAIN_COMMUNAL_DON',3,'transmission_matsf',    'Transmission au MATSF central'),
 ('TERRAIN_COMMUNAL_DON',4,'acceptation_don',       'Acceptation don MATSF'),
 ('TERRAIN_COMMUNAL_DON',5,'inscription_ccdf',      'Inscription CCDF'),
 ('TERRAIN_COMMUNAL_DON',6,'cisj_em',               'CISJ EM'),
 ('TERRAIN_COMMUNAL_DON',7,'demande_affectation_meah','Demande d''affectation MEAH'),
 -- EXPROPRIATION -------------------------------------------------------
 ('EXPROPRIATION',1,'arrete_commodo_incommodo','Arrete commodo-incommodo'),
 ('EXPROPRIATION',2,'dup',                      'DUP'),
 ('EXPROPRIATION',3,'cesibilite_jo',            'Arrete de cessibilite + insertion JO'),
 ('EXPROPRIATION',4,'affichage_cae',            'Affichage et constitution CAE'),
 ('EXPROPRIATION',5,'descente_cae_eds',         'Descente CAE et EDS'),
 ('EXPROPRIATION',6,'visa_eds',                 'VISA EDS (DOE/DDPF/MEAH)'),
 ('EXPROPRIATION',7,'approbation_eds',          'Approbation EDS (MEF)'),
 ('EXPROPRIATION',8,'consignation',             'Consignation'),
 ('EXPROPRIATION',9,'notification_expropries',  'Notification des expropries'),
 ('EXPROPRIATION',10,'requete_ordonnance',      'Requete ordonnance d''expropriation'),
 ('EXPROPRIATION',11,'inscription_lf',          'Inscription LF'),
 ('EXPROPRIATION',12,'production_pieces',       'Production des pieces'),
 ('EXPROPRIATION',13,'paiement_indemnites',     'Paiement des indemnites')
) AS v(pcode, ordre, code, libelle) ON v.pcode = t.code;

SELECT pt.code, count(em.id) AS nb_etapes
FROM suivi.procedure_type pt
LEFT JOIN suivi.procedure_etape_modele em ON em.procedure_type_id = pt.id
GROUP BY pt.code ORDER BY pt.code;
