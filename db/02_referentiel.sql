-- =====================================================================
-- suivi_paaep - Copie du referentiel geographique
-- Source : base "reforme", schema "outils_reforme" (meme instance, port 5433)
--          - outils_reforme.region      (id, nom)
--          - outils_reforme.district    (id, nom, region_id)
--          - outils_reforme.commune     (id, nom, district_id)
--          - outils_reforme.district_csv(x=lon, y=lat WGS84)
--          - public.temp_communes       (x=lon, y=lat WGS84)
-- Cible  : base "suivi_paaep", schema "suivi"
--
-- A executer avec : psql -p 5433 -d suivi_paaep -f 02_referentiel.sql
-- (adapter le mot de passe via : \set pgpass 'xxxx')
-- =====================================================================

\set ON_ERROR_STOP on
\if :{?pgpass}
\else
\set pgpass 'postgres'
\endif

CREATE EXTENSION IF NOT EXISTS postgres_fdw;

DROP SERVER IF EXISTS src_reforme CASCADE;
CREATE SERVER src_reforme FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host 'localhost', port '5433', dbname 'reforme');
CREATE USER MAPPING FOR CURRENT_USER SERVER src_reforme
    OPTIONS (user 'postgres', password :'pgpass');

CREATE SCHEMA IF NOT EXISTS src_ref;
IMPORT FOREIGN SCHEMA outils_reforme LIMIT TO (region, district, commune, district_csv)
    FROM SERVER src_reforme INTO src_ref;
IMPORT FOREIGN SCHEMA public LIMIT TO (temp_communes)
    FROM SERVER src_reforme INTO src_ref;

-- ---------------------------------------------------------------------
-- Materialisation en tables locales (pour disposer de ctid / index locaux)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS src_ref.stg_region, src_ref.stg_district, src_ref.stg_commune,
                     src_ref.stg_district_csv, src_ref.stg_temp_communes;
CREATE TABLE src_ref.stg_region        AS SELECT * FROM src_ref.region;
CREATE TABLE src_ref.stg_district      AS SELECT * FROM src_ref.district;
CREATE TABLE src_ref.stg_district_csv  AS SELECT * FROM src_ref.district_csv;
CREATE TABLE src_ref.stg_commune       AS
    SELECT id, nom, district_id,
           row_number() OVER (PARTITION BY lower(trim(nom)) ORDER BY id) AS rn
    FROM src_ref.commune;
CREATE TABLE src_ref.stg_temp_communes AS
    SELECT commune, x, y,
           row_number() OVER (PARTITION BY lower(trim(commune))
                              ORDER BY x NULLS LAST, y NULLS LAST) AS rn
    FROM src_ref.temp_communes;

-- On peut supprimer le lien distant : les donnees sont locales
DROP SERVER src_reforme CASCADE;

-- ---------------------------------------------------------------------
-- REGION (code officiel derive des districts + centroide calcule)
-- ---------------------------------------------------------------------
INSERT INTO suivi.region (id, nom, code, latitude, longitude)
SELECT r.id,
       r.nom,
       min(dc.c_rg)::text,
       round(avg(dc.y)::numeric, 6)::double precision,
       round(avg(dc.x)::numeric, 6)::double precision
FROM src_ref.stg_region r
LEFT JOIN src_ref.stg_district d
       ON d.region_id = r.id
LEFT JOIN src_ref.stg_district_csv dc
       ON upper(trim(dc.district)) = upper(trim(d.nom))
GROUP BY r.id, r.nom
ON CONFLICT (id) DO UPDATE
   SET nom = EXCLUDED.nom, code = EXCLUDED.code,
       latitude = EXCLUDED.latitude, longitude = EXCLUDED.longitude;

-- ---------------------------------------------------------------------
-- DISTRICT (coordonnees WGS84 de district_csv)
-- ---------------------------------------------------------------------
INSERT INTO suivi.district (id, nom, region_id, code, latitude, longitude)
SELECT d.id, d.nom, d.region_id, dc.c_dst::text, dc.y, dc.x
FROM src_ref.stg_district d
LEFT JOIN src_ref.stg_district_csv dc
       ON upper(trim(dc.district)) = upper(trim(d.nom))
ON CONFLICT (id) DO UPDATE
   SET nom = EXCLUDED.nom, region_id = EXCLUDED.region_id,
       code = EXCLUDED.code, latitude = EXCLUDED.latitude, longitude = EXCLUDED.longitude;

-- ---------------------------------------------------------------------
-- COMMUNE (coordonnees WGS84 de public.temp_communes, appariement par nom)
-- ---------------------------------------------------------------------
INSERT INTO suivi.commune (id, nom, district_id, latitude, longitude, lat_wgs84, lon_wgs84)
SELECT c.id, c.nom, c.district_id, t.y, t.x, t.y, t.x
FROM src_ref.stg_commune c
LEFT JOIN src_ref.stg_temp_communes t
       ON lower(trim(t.commune)) = lower(trim(c.nom)) AND t.rn = c.rn
ON CONFLICT (id) DO UPDATE
   SET nom = EXCLUDED.nom, district_id = EXCLUDED.district_id,
       latitude = EXCLUDED.latitude, longitude = EXCLUDED.longitude,
       lat_wgs84 = EXCLUDED.lat_wgs84, lon_wgs84 = EXCLUDED.lon_wgs84;

-- ---------------------------------------------------------------------
-- Synchronisation des sequences (au cas ou des lignes seraient ajoutees)
-- ---------------------------------------------------------------------
SELECT setval(pg_get_serial_sequence('suivi.region','id'),   COALESCE(max(id),1)) FROM suivi.region;
SELECT setval(pg_get_serial_sequence('suivi.district','id'), COALESCE(max(id),1)) FROM suivi.district;
SELECT setval(pg_get_serial_sequence('suivi.commune','id'),  COALESCE(max(id),1)) FROM suivi.commune;

DROP SCHEMA IF EXISTS src_ref CASCADE;

-- Recapitulatif
SELECT 'regions'  AS niveau, count(*) FROM suivi.region
UNION ALL SELECT 'districts', count(*) FROM suivi.district
UNION ALL SELECT 'communes',  count(*) FROM suivi.commune
UNION ALL SELECT 'communes_avec_coords', count(*) FROM suivi.commune WHERE latitude IS NOT NULL;
