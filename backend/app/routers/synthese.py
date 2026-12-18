from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import AppUser, Pap, ParcellePap, Region, Site

router = APIRouter(prefix="/api/synthese", tags=["synthese"])

CIRCUIT_LABEL = {
    "EXP": "Propriété privée titrée – expropriation (DUP)",
    "AFF": "Affectation au MEAH – domaine privé de l'État (DPE)",
    "COL": "Terrain communal : don à l'État puis affectation",
    "DPU": "Domaine public",
    "ADET": "À qualifier",
    "DPE": "DPE",
    "COMMUNAL": "Terrain communal",
    "PPT-DUP": "Propriété privée titrée (DUP)",
    "PPT-AMIABLE": "Propriété privée titrée (amiable)",
    "MILITAIRE": "Emprise militaire",
}


@router.get("/regions")
def regions_synthese(db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    site_counts = dict(
        db.query(Site.region_id, func.count(Site.id)).group_by(Site.region_id).all()
    )
    parc_rows = (
        db.query(
            Site.region_id,
            func.count(ParcellePap.id),
            func.coalesce(func.sum(ParcellePap.superficie_projet_m2), 0),
        )
        .join(ParcellePap, ParcellePap.site_id == Site.id)
        .group_by(Site.region_id)
        .all()
    )
    parc = {r[0]: (r[1], float(r[2] or 0)) for r in parc_rows}
    out = []
    for region in db.query(Region).order_by(Region.nom).all():
        nb_sites = site_counts.get(region.id, 0)
        nb_p, surf = parc.get(region.id, (0, 0.0))
        if nb_sites == 0 and nb_p == 0:
            continue
        out.append(
            {
                "id": region.id,
                "nom": region.nom,
                "nb_sites": nb_sites,
                "nb_parcelles": nb_p,
                "surface_m2": surf,
            }
        )
    return out


@router.get("/regions/{region_id}")
def region_synthese(
    region_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    region = db.get(Region, region_id)
    if not region:
        raise HTTPException(status_code=404, detail="Region introuvable")

    rows = (
        db.query(
            ParcellePap.circuit,
            func.count(ParcellePap.id),
            func.coalesce(func.sum(ParcellePap.superficie_projet_m2), 0),
            func.min(ParcellePap.liberation_projetee_base),
            func.max(ParcellePap.liberation_projetee_base),
            func.max(ParcellePap.liberation_projetee_accel),
        )
        .join(Site, Site.id == ParcellePap.site_id)
        .filter(Site.region_id == region_id)
        .group_by(ParcellePap.circuit)
        .order_by(ParcellePap.circuit)
        .all()
    )
    par_circuit = []
    tot_nb = 0
    tot_surf = 0.0
    for circuit, nb, surf, minb, maxb, maxa in rows:
        gain = (maxb - maxa).days if (maxb and maxa) else None
        par_circuit.append(
            {
                "circuit": circuit,
                "libelle": CIRCUIT_LABEL.get(circuit, circuit or "Non qualifie"),
                "nb_parcelles": nb,
                "surface_m2": float(surf or 0),
                "liberation_min_base": minb.isoformat() if minb else None,
                "liberation_max_base": maxb.isoformat() if maxb else None,
                "liberation_max_accel": maxa.isoformat() if maxa else None,
                "gain_jours": gain,
            }
        )
        tot_nb += nb
        tot_surf += float(surf or 0)

    nb_sites = db.query(func.count(Site.id)).filter(Site.region_id == region_id).scalar()
    nb_paps = (
        db.query(func.count(Pap.id))
        .join(ParcellePap, Pap.parcelle_id == ParcellePap.id)
        .join(Site, Site.id == ParcellePap.site_id)
        .filter(Site.region_id == region_id)
        .scalar()
    )

    today = date.today()
    seuil = today - timedelta(days=90)
    base_filter = [
        Site.region_id == region_id,
        ParcellePap.liberation_projetee_base.isnot(None),
        ParcellePap.date_liberation_effective.is_(None),
    ]
    sites_retard_base = (
        db.query(func.count(ParcellePap.id))
        .join(Site, Site.id == ParcellePap.site_id)
        .filter(*base_filter, ParcellePap.liberation_projetee_base < seuil)
        .scalar()
    )
    cessibilite_depassee = (
        db.query(func.count(ParcellePap.id))
        .join(Site, Site.id == ParcellePap.site_id)
        .filter(
            Site.region_id == region_id,
            ParcellePap.circuit == "EXP",
            ParcellePap.date_liberation_effective.is_(None),
        )
        .scalar()
    )
    date_limite = (
        db.query(func.min(Site.date_butoir))
        .filter(Site.region_id == region_id, Site.date_butoir.isnot(None))
        .scalar()
    )
    jours_restants = (date_limite - today).days if date_limite else None

    return {
        "region": {"id": region.id, "nom": region.nom},
        "totaux": {
            "nb_sites": nb_sites,
            "nb_parcelles": tot_nb,
            "surface_m2": tot_surf,
            "nb_paps": nb_paps or 0,
        },
        "par_circuit": par_circuit,
        "indicateurs": {
            "sites_retard_base": sites_retard_base,
            "cessibilite_depassee": cessibilite_depassee,
            "date_limite": date_limite.isoformat() if date_limite else None,
            "jours_restants": jours_restants,
            "pap_preidentifiees": nb_paps or 0,
        },
    }
