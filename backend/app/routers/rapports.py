from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import (
    AppUser,
    Commune,
    Dao,
    DaoSite,
    District,
    Pap,
    ParcellePap,
    PlainteMgp,
    RecensementCel,
    Region,
    Site,
)
from ..services.alertes import get_alertes

router = APIRouter(prefix="/api", tags=["rapports"])


def _parse_date(value: str | None) -> date:
    if not value:
        return date.today()
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return date.today()


def _week_range(ref: date) -> tuple[date, date]:
    start = ref - timedelta(days=ref.weekday())  # lundi
    return start, start + timedelta(days=6)      # dimanche


def _etapes_par_site(db: Session, start: date, end: date) -> dict[int, int]:
    rows = db.execute(
        text(
            "SELECT site_id, count(*) AS n FROM suivi.site_etape "
            "WHERE date_realisation BETWEEN :s AND :e GROUP BY site_id"
        ),
        {"s": start, "e": end},
    ).all()
    return {r[0]: r[1] for r in rows}


def _etapes_prevues_par_site(db: Session, start: date, end: date) -> dict[int, int]:
    rows = db.execute(
        text(
            "SELECT site_id, count(*) AS n FROM suivi.site_etape "
            "WHERE date_prevue BETWEEN :s AND :e GROUP BY site_id"
        ),
        {"s": start, "e": end},
    ).all()
    return {r[0]: r[1] for r in rows}


@router.get("/rapport-hebdo")
def rapport_hebdo(
    date_ref: str | None = Query(None, alias="date", description="Une date de la semaine (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    ref = _parse_date(date_ref)
    start, end = _week_range(ref)
    p_start, p_end = start - timedelta(days=7), start - timedelta(days=1)

    av_rows = db.execute(text("SELECT site_id, avancement_pct FROM suivi.v_site_avancement")).all()
    av = {r[0]: float(r[1] or 0) for r in av_rows}

    alerts = get_alertes(db)
    alerts_par_site: dict[int, int] = {}
    for a in alerts:
        alerts_par_site[a["site_id"]] = alerts_par_site.get(a["site_id"], 0) + 1

    realises = _etapes_par_site(db, start, end)
    prevus = _etapes_prevues_par_site(db, start, end)
    p_realises = _etapes_par_site(db, p_start, p_end)

    daos = db.query(Dao).order_by(Dao.numero).all()
    par_dao = []
    all_site_ids: set[int] = set()
    tot = {"nb_sites": 0, "montant_usd": 0.0, "jalons_realises": 0, "jalons_prevus": 0, "alertes": 0}
    for dao in daos:
        site_ids = [l.site_id for l in db.query(DaoSite).filter(DaoSite.dao_id == dao.id).all()]
        all_site_ids.update(site_ids)
        r = sum(realises.get(s, 0) for s in site_ids)
        pv = sum(prevus.get(s, 0) for s in site_ids)
        pr = sum(p_realises.get(s, 0) for s in site_ids)
        al = sum(alerts_par_site.get(s, 0) for s in site_ids)
        avances = [av.get(s, 0) for s in site_ids]
        par_dao.append(
            {
                "id": dao.id,
                "numero": dao.numero,
                "intitule": dao.intitule,
                "zone": dao.zone,
                "statut_contrat": dao.statut_contrat,
                "montant_usd": float(dao.montant_usd or 0),
                "nb_sites": len(site_ids),
                "avancement_moyen": round(sum(avances) / len(avances), 1) if avances else 0,
                "jalons_realises": r,
                "jalons_prevus": pv,
                "jalons_realises_semaine_precedente": pr,
                "delta_jalons": r - pr,
                "alertes": al,
            }
        )
        tot["montant_usd"] += float(dao.montant_usd or 0)
        tot["jalons_realises"] += r
        tot["jalons_prevus"] += pv
        tot["alertes"] += al

    tot["nb_sites"] = len(all_site_ids)

    jalons = db.execute(
        text(
            "SELECT e.id, e.site_id, s.nom AS site, e.libelle AS etape, "
            "       e.statut, e.date_realisation "
            "FROM suivi.site_etape e JOIN suivi.site s ON s.id = e.site_id "
            "WHERE e.date_realisation BETWEEN :s AND :e "
            "ORDER BY e.date_realisation, s.nom"
        ),
        {"s": start, "e": end},
    ).mappings().all()

    plaintes_ouvertes = (
        db.query(PlainteMgp).filter(PlainteMgp.date_resolution.is_(None)).count()
    )

    return {
        "semaine": {"debut": start.isoformat(), "fin": end.isoformat()},
        "semaine_precedente": {"debut": p_start.isoformat(), "fin": p_end.isoformat()},
        "totaux": {
            "nb_daos": len(daos),
            "nb_sites": tot["nb_sites"],
            "montant_total_usd": round(tot["montant_usd"], 2),
            "jalons_realises": tot["jalons_realises"],
            "jalons_prevus": tot["jalons_prevus"],
            "alertes": tot["alertes"],
            "plaintes_ouvertes": plaintes_ouvertes,
        },
        "par_dao": par_dao,
        "jalons_realises": [dict(j) for j in jalons],
    }


@router.get("/sites/{site_id}/fiche")
def fiche_site(site_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    site = db.get(Site, site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site introuvable")

    region = db.get(Region, site.region_id) if site.region_id else None
    district = db.get(District, site.district_id) if site.district_id else None
    commune = db.get(Commune, site.commune_id) if site.commune_id else None

    av_rows = db.execute(
        text("SELECT avancement_pct FROM suivi.v_site_avancement WHERE site_id = :id"), {"id": site_id}
    ).all()
    avancement = float(av_rows[0][0]) if av_rows else 0.0

    links = db.query(DaoSite).filter(DaoSite.site_id == site_id).all()
    daos = [
        {"id": l.dao.id, "numero": l.dao.numero, "intitule": l.dao.intitule, "lot": l.lot}
        for l in links
        if l.dao
    ]

    etapes = [
        {
            "ordre": e.ordre,
            "libelle": e.libelle,
            "statut": e.statut,
            "date_prevue": e.date_prevue.isoformat() if e.date_prevue else None,
            "date_realisation": e.date_realisation.isoformat() if e.date_realisation else None,
        }
        for e in site.etapes
    ]

    parcelles = [
        {
            "code_parcelle": p.code_parcelle,
            "numero_ep": p.numero_ep,
            "reference_titre": p.reference_titre,
            "section_localite": p.section_localite,
            "nom_propriete": p.nom_propriete,
            "proprietaire": p.proprietaire,
            "statut_juridique": p.statut_juridique,
            "nature_bien": p.nature_bien,
            "circuit": p.circuit,
            "superficie_projet_m2": float(p.superficie_projet_m2) if p.superficie_projet_m2 else None,
            "surface_totale_m2": float(p.surface_totale_m2) if p.surface_totale_m2 else None,
            "surface_emprise_m2": float(p.surface_emprise_m2) if p.surface_emprise_m2 else None,
            "etape_actuelle": p.etape_actuelle,
            "pct_avancement": float(p.pct_avancement) if p.pct_avancement else None,
            "date_liberation_effective": p.date_liberation_effective.isoformat() if p.date_liberation_effective else None,
            "niveau_risque": p.niveau_risque,
            "statut": p.statut,
            "montant_indemnisation": float(p.montant_indemnisation) if p.montant_indemnisation else None,
            "statut_paiement": p.statut_paiement,
        }
        for p in db.query(ParcellePap).filter(ParcellePap.site_id == site_id).all()
    ]

    paps = [
        {
            "code_pap": a.code_pap,
            "nom": a.nom,
            "parcelle": a.parcelle.code_parcelle if a.parcelle else None,
            "qualite": a.qualite,
            "categorie_nes5": a.categorie_nes5,
            "vulnerable": a.vulnerable,
            "total": float(a.total) if a.total else None,
            "paiement_effectif": a.paiement_effectif.isoformat() if a.paiement_effectif else None,
            "statut_plainte": a.statut_plainte,
        }
        for a in db.query(Pap)
        .join(ParcellePap, ParcellePap.id == Pap.parcelle_id)
        .filter(ParcellePap.site_id == site_id)
        .all()
    ]

    recensements = [
        {
            "statut_recensement": r.statut_recensement,
            "statut_bornage": r.statut_bornage,
            "date_derniere_mission": r.date_derniere_mission.isoformat() if r.date_derniere_mission else None,
        }
        for r in db.query(RecensementCel).filter(RecensementCel.site_id == site_id).all()
    ]

    plaintes = [
        {
            "objet": p.objet,
            "plaignant": p.plaignant,
            "date_depot": p.date_depot.isoformat() if p.date_depot else None,
            "statut_traitement": p.statut_traitement,
        }
        for p in db.query(PlainteMgp).filter(PlainteMgp.site_id == site_id).all()
    ]

    return {
        "site": {
            "id": site.id,
            "code": site.code,
            "nom": site.nom,
            "zone": site.zone,
            "composante": site.composante,
            "ville_district": site.ville_district,
            "region": region.nom if region else None,
            "district": district.nom if district else None,
            "commune": commune.nom if commune else None,
            "latitude": site.latitude,
            "longitude": site.longitude,
            "statut_foncier": site.statut_foncier,
            "enjeu_foncier": site.enjeu_foncier,
            "statut_pr": site.statut_pr,
            "date_besoin_liberation": site.date_besoin_liberation.isoformat() if site.date_besoin_liberation else None,
            "date_butoir": site.date_butoir.isoformat() if site.date_butoir else None,
            "procedure": site.procedure_type.libelle if site.procedure_type else None,
            "nb_parcelles": site.nb_parcelles,
            "surface_totale_m2": float(site.surface_totale_m2) if site.surface_totale_m2 else None,
            "observations": site.observations,
            "avancement_pct": avancement,
        },
        "daos": daos,
        "etapes": etapes,
        "parcelles": parcelles,
        "paps": paps,
        "recensements": recensements,
        "plaintes": plaintes,
        "alertes": get_alertes(db, site_id=site_id),
        "genere_le": date.today().isoformat(),
    }
