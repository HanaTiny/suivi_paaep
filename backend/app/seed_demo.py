"""Jeu de donnees de demonstration (PAAEP).

Usage :
    python -m app.seed_demo          # ajoute si la base est vide
    python -m app.seed_demo --reset  # purge puis recharge

Les donnees sont indicatives (villes du programme PAAEP) et servent a
illustrer la cartographie, le suivi foncier et les alertes.
"""

import sys
from datetime import date, timedelta
from decimal import Decimal

from .database import SessionLocal
from .models import (
    Commune,
    Dao,
    DaoSite,
    DocumentSource,
    ParcellePap,
    PlainteMgp,
    ProcedureEtapeModele,
    RecensementCel,
    Site,
    SiteEtape,
)
from .seed import ensure_admin

SITES = [
    # nom, zone, ville, statut_foncier, procedure_code, commune
    ("Ankadikely Ilafy", "Grand Tanà", "Antananarivo", "PPT", "DUP", "Antananarivo"),
    ("Ankijana", "Grand Tanà", "Antananarivo", "DPE", "AFFECTATION_DPE", "Antananarivo"),
    ("Brise-charge", "Grand Tanà", "Antananarivo", "NINC", "AFFECTATION_DPE", "Antananarivo"),
    ("Antsirabe Nord", "Ville secondaire", "Antsirabe", "PPT", "DUP", "Antsirabe"),
    ("Mahajanga I Centre", "Ville secondaire", "Mahajanga", "EM", "AFFECTATION_DPE", "Mahajanga I"),
    ("Fianarantsoa Est", "Ville secondaire", "Fianarantsoa", "Communal", "TERRAIN_COMMUNAL", None),
    ("Manakara Centre", "Ville secondaire", "Manakara", "Domaine public", "DOMAINE_PUBLIC", None),
    ("Antsiranana Sud", "Ville secondaire", "Antsiranana", "DPE", "AFFECTATION_DPE", "Antsiranana"),
]

DAOS = [
    # numero, intitule, montant, zone, statut, remise_offres offset (jours)
    ("DAO 16", "Travaux AEP Grand Tanà - lot 1", 12.5, "Grand Tanà", "en_cours", -40),
    ("DAO 21", "Travaux AEP Grand Tanà - lot 2", 9.8, "Grand Tanà", "en_cours", -25),
    ("DAO P16", "Reseau AEP Antsirabe", 6.4, "Ville secondaire", "signe", -70),
    ("DAO 1", "Adduction Mahajanga", 15.2, "Ville secondaire", "offres_remises", -10),
    ("DAO 15", "Extension Fianarantsoa", 7.1, "Ville secondaire", "a_lancer", 25),
    ("DAO 23", "Travaux Manakara / Antsiranana", 11.3, "Ville secondaire", "a_lancer", 45),
]

LINKS = [
    ("DAO 16", "Ankadikely Ilafy"),
    ("DAO 16", "Ankijana"),
    ("DAO 21", "Brise-charge"),
    ("DAO 21", "Ankadikely Ilafy"),
    ("DAO P16", "Antsirabe Nord"),
    ("DAO 1", "Mahajanga I Centre"),
    ("DAO 15", "Fianarantsoa Est"),
    ("DAO 23", "Manakara Centre"),
    ("DAO 23", "Antsiranana Sud"),
]


def _procedure_etapes(db, code):
    from .models import ProcedureType

    pt = db.query(ProcedureType).filter(ProcedureType.code == code).first()
    if not pt:
        return None, []
    etapes = (
        db.query(ProcedureEtapeModele)
        .filter(ProcedureEtapeModele.procedure_type_id == pt.id)
        .order_by(ProcedureEtapeModele.ordre)
        .all()
    )
    return pt, etapes


def _coords(db, commune_name):
    if not commune_name:
        return None, None
    c = db.query(Commune).filter(Commune.nom == commune_name).first()
    if c and c.latitude and c.longitude:
        return c.latitude, c.longitude
    return None, None


def reset(db):
    for model in (DaoSite, SiteEtape, ParcellePap, RecensementCel, PlainteMgp, DocumentSource, Site, Dao):
        db.query(model).delete()
    db.commit()


def run(reset_first=False):
    ensure_admin()
    db = SessionLocal()
    try:
        if reset_first:
            reset(db)
        if db.query(Site).count() > 0:
            print("Base deja peuplee : utilisez --reset pour recharger.")
            return

        today = date.today()
        sites = {}
        for nom, zone, ville, statut, pcode, commune_nom in SITES:
            pt, etapes = _procedure_etapes(db, pcode)
            lat, lon = _coords(db, commune_nom)
            site = Site(
                nom=nom,
                zone=zone,
                ville_district=ville,
                statut_foncier=statut,
                procedure_type_id=pt.id if pt else None,
                latitude=lat,
                longitude=lon,
                observations="Donnee de demonstration",
            )
            db.add(site)
            db.flush()
            for i, m in enumerate(etapes):
                statut_etape = "termine" if i < len(etapes) // 2 else "a_initier"
                date_prevue = today - timedelta(days=len(etapes) - i) * 10
                if i == len(etapes) // 2:
                    date_prevue = today - timedelta(days=3)  # declenche une alerte
                db.add(
                    SiteEtape(
                        site_id=site.id,
                        procedure_etape_modele_id=m.id,
                        ordre=m.ordre,
                        libelle=m.libelle,
                        statut=statut_etape,
                        date_prevue=date_prevue,
                        date_realisation=date_prevue if statut_etape == "termine" else None,
                    )
                )
            db.add(
                RecensementCel(
                    site_id=site.id,
                    statut_recensement="partiel",
                    statut_bornage="non_fait",
                    date_derniere_mission=today - timedelta(days=20),
                )
            )
            db.add(
                ParcellePap(
                    site_id=site.id,
                    numero_ep=f"EP-{site.id:03d}-1",
                    reference_titre="Titre 1234/ABCD",
                    section_localite=ville,
                    proprietaire="RAKOTO Jean",
                    surface_totale_m2=Decimal("1500"),
                    surface_emprise_m2=Decimal("850"),
                    statut="PPT",
                    montant_indemnisation=Decimal("25000000"),
                    statut_paiement="non_paye",
                )
            )
            sites[nom] = site
        db.flush()

        for numero, intitule, montant, zone, statut, offset in DAOS:
            db.add(
                Dao(
                    numero=numero,
                    intitule=intitule,
                    montant_usd=Decimal(montant),
                    zone=zone,
                    programme="PAAEP",
                    type_revue="a_priori" if zone == "Grand Tanà" else "a_posteriori",
                    statut_contrat=statut,
                    date_lancement_prevue=today - timedelta(days=90),
                    date_lancement_reelle=today - timedelta(days=85),
                    date_remise_offres=today + timedelta(days=offset),
                )
            )
        db.flush()

        daos = {d.numero: d for d in db.query(Dao).all()}
        for numero, site_nom in LINKS:
            if numero in daos and site_nom in sites:
                db.add(DaoSite(dao_id=daos[numero].id, site_id=sites[site_nom].id, lot="Lot 1"))

        db.add(
            PlainteMgp(
                site_id=sites["Ankadikely Ilafy"].id,
                objet="Nuisance travaux - acces riverain",
                plaignant="Association Fokontany",
                date_depot=today - timedelta(days=12),
                statut_traitement="en_cours",
            )
        )
        db.add(
            DocumentSource(
                fichier="Suivi_Foncier_SUD_MAJ.xlsx",
                onglet="Suivi Foncier a jour",
                date_document=date(2026, 7, 27),
                entite="site",
                entite_id=sites["Antsirabe Nord"].id,
                description="Import initial (demonstration)",
            )
        )
        db.commit()
        print(f"Demo chargee : {db.query(Site).count()} sites, {db.query(Dao).count()} DAO.")
    finally:
        db.close()


if __name__ == "__main__":
    run(reset_first="--reset" in sys.argv)
