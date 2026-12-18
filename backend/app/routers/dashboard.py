from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import (
    AppUser,
    Dao,
    DaoLot,
    DaoSite,
    Pap,
    ParcellePap,
    PlainteMgp,
    Region,
    Site,
)
from ..schemas import DashboardResume
from ..services.alertes import alertes_par_site, get_alertes

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/resume", response_model=DashboardResume)
def resume(db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    montant = db.query(func.coalesce(func.sum(Dao.montant_usd), 0)).scalar()
    par_statut = dict(
        db.query(Site.statut_foncier, func.count(Site.id))
        .group_by(Site.statut_foncier)
        .all()
    )
    par_statut_juridique = dict(
        db.query(ParcellePap.statut_juridique, func.count(ParcellePap.id))
        .group_by(ParcellePap.statut_juridique)
        .all()
    )
    par_circuit = dict(
        db.query(ParcellePap.circuit, func.count(ParcellePap.id))
        .group_by(ParcellePap.circuit)
        .all()
    )
    par_zone = dict(db.query(Site.zone, func.count(Site.id)).group_by(Site.zone).all())
    par_region = dict(
        db.query(Region.nom, func.count(Site.id))
        .join(Site, Site.region_id == Region.id)
        .group_by(Region.nom)
        .all()
    )
    surface = db.query(func.coalesce(func.sum(ParcellePap.superficie_projet_m2), 0)).scalar()
    indem = db.query(func.coalesce(func.sum(Pap.total), 0)).scalar()
    return DashboardResume(
        nb_daos=db.query(func.count(Dao.id)).scalar(),
        nb_sites=db.query(func.count(Site.id)).scalar(),
        nb_parcelles=db.query(func.count(ParcellePap.id)).scalar(),
        nb_paps=db.query(func.count(Pap.id)).scalar(),
        nb_pap_payees=db.query(func.count(Pap.id)).filter(Pap.paiement_effectif.isnot(None)).scalar(),
        surface_projet_m2=float(surface or 0),
        montant_total_usd=float(montant or 0),
        montant_indemnisations_ar=float(indem or 0),
        nb_alertes=len(get_alertes(db)),
        nb_plaintes_ouvertes=db.query(func.count(PlainteMgp.id))
        .filter((PlainteMgp.date_resolution.is_(None)))
        .scalar(),
        par_statut_foncier={k or "NON DEFINI": v for k, v in par_statut.items()},
        par_statut_juridique={k or "NON QUALIFIE": v for k, v in par_statut_juridique.items()},
        par_circuit={k or "NON DEFINI": v for k, v in par_circuit.items()},
        par_zone={k or "NON DEFINI": v for k, v in par_zone.items()},
        par_region={k or "NON DEFINI": v for k, v in par_region.items()},
    )


@router.get("/dashboard/par-dao")
def par_dao(db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    av_rows = db.execute(text("SELECT site_id, avancement_pct FROM suivi.v_site_avancement")).all()
    av = {r[0]: float(r[1] or 0) for r in av_rows}
    alerts = get_alertes(db)
    alerts_par_site: dict[int, int] = {}
    for a in alerts:
        alerts_par_site[a["site_id"]] = alerts_par_site.get(a["site_id"], 0) + 1

    result = []
    for dao in db.query(Dao).order_by(Dao.numero).all():
        links = db.query(DaoSite).filter(DaoSite.dao_id == dao.id).all()
        site_ids = [link.site_id for link in links]
        avances = [av.get(sid, 0) for sid in site_ids]
        alerts_count = sum(alerts_par_site.get(sid, 0) for sid in site_ids)
        result.append(
            {
                "id": dao.id,
                "numero": dao.numero,
                "intitule": dao.intitule,
                "zone": dao.zone,
                "montant_usd": float(dao.montant_usd or 0),
                "statut_contrat": dao.statut_contrat,
                "date_remise_offres": dao.date_remise_offres,
                "nb_sites": len(site_ids),
                "avancement_moyen": round(sum(avances) / len(avances), 1) if avances else 0,
                "nb_alertes": alerts_count,
            }
        )
    return result


@router.get("/dashboard/dao/{dao_id}")
def dao_dashboard(
    dao_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    """Situation complete d'un DAO : avancement, criticite, sites, parcelles,
    lots, PAP et repartition foncier / non foncier."""
    dao = db.get(Dao, dao_id)
    if not dao:
        raise HTTPException(status_code=404, detail="DAO introuvable")

    links = db.query(DaoSite).filter(DaoSite.dao_id == dao_id).all()
    site_ids = sorted({link.site_id for link in links})
    sites = (
        db.query(Site).filter(Site.id.in_(site_ids)).order_by(Site.nom).all()
        if site_ids
        else []
    )
    site_by_id = {s.id: s for s in sites}

    if site_ids:
        parcelles = (
            db.query(ParcellePap)
            .filter(
                or_(
                    ParcellePap.dao_id == dao_id,
                    ParcellePap.site_id.in_(site_ids),
                )
            )
            .all()
        )
    else:
        parcelles = db.query(ParcellePap).filter(ParcellePap.dao_id == dao_id).all()
    parcelle_ids = [p.id for p in parcelles]

    paps = (
        db.query(Pap).filter(Pap.parcelle_id.in_(parcelle_ids)).all()
        if parcelle_ids
        else []
    )
    parc_by_id = {p.id: p for p in parcelles}
    pap_payes = sum(1 for a in paps if a.paiement_effectif is not None)
    pap_vulnerables = sum(
        1 for a in paps if (a.vulnerable or "").lower().startswith("oui")
    )
    plaintes_ouvertes = (
        db.query(func.count(PlainteMgp.id))
        .filter(
            PlainteMgp.site_id.in_(site_ids),
            PlainteMgp.date_resolution.is_(None),
        )
        .scalar()
        if site_ids
        else 0
    )

    avancement_map = {
        r[0]: float(r[1] or 0)
        for r in db.execute(
            text("SELECT site_id, avancement_pct FROM suivi.v_site_avancement")
        ).all()
    }
    avances = [avancement_map.get(sid, 0) for sid in site_ids]
    if avances and any(v > 0 for v in avances):
        avancement = round(sum(avances) / len(avances), 1)
    elif parcelles:
        avancement = round(
            sum(float(p.pct_avancement or 0) for p in parcelles) / len(parcelles), 1
        )
    elif avances:
        avancement = 0.0
    else:
        avancement = 0.0

    alertes_site = alertes_par_site(db)
    nb_alertes = sum(alertes_site.get(sid, 0) for sid in site_ids)

    nb_parc_site: dict[int, int] = {}
    for p in parcelles:
        if p.site_id:
            nb_parc_site[p.site_id] = nb_parc_site.get(p.site_id, 0) + 1
    nb_pap_parcelle: dict[int, int] = {}
    for a in paps:
        if a.parcelle_id:
            nb_pap_parcelle[a.parcelle_id] = nb_pap_parcelle.get(a.parcelle_id, 0) + 1
    nb_pap_site: dict[int, int] = {}
    for pid, n in nb_pap_parcelle.items():
        p = parc_by_id.get(pid)
        if p and p.site_id:
            nb_pap_site[p.site_id] = nb_pap_site.get(p.site_id, 0) + n

    pct_par_site: dict[int, list[float]] = {}
    for p in parcelles:
        if p.site_id:
            pct_par_site.setdefault(p.site_id, []).append(float(p.pct_avancement or 0))

    nature = {"Bien foncier": 0, "Non foncier": 0, "À déterminer": 0, "Non renseigné": 0}
    for p in parcelles:
        if p.nature_bien in ("Bien foncier", "Non foncier", "À déterminer"):
            nature[p.nature_bien] += 1
        else:
            nature["Non renseigné"] += 1

    par_statut: dict[str, int] = {}
    par_circuit: dict[str, int] = {}
    for p in parcelles:
        par_statut[p.statut_juridique or "Non qualifié"] = (
            par_statut.get(p.statut_juridique or "Non qualifié", 0) + 1
        )
        par_circuit[p.circuit or "Non défini"] = (
            par_circuit.get(p.circuit or "Non défini", 0) + 1
        )

    # Criticite : alertes + risques parcelles + enjeu foncier + avancement faible.
    crit = sum(1 for p in parcelles if (p.niveau_risque or "").lower().startswith("critique"))
    eleve = sum(1 for p in parcelles if (p.niveau_risque or "").lower().startswith("élev"))
    enjeu_eleve = sum(1 for s in sites if (s.enjeu_foncier or "").lower().startswith("élev"))
    score = (
        nb_alertes * 2
        + crit * 3
        + eleve * 2
        + enjeu_eleve * 2
        + pap_vulnerables * 2
        + (1 if len(paps) - pap_payes > 0 else 0)
        + plaintes_ouvertes * 2
    )
    if sites and avancement < 25:
        score += 3
    if score >= 12:
        niveau = "Critique"
    elif score >= 6:
        niveau = "Élevé"
    elif score >= 2:
        niveau = "Moyen"
    else:
        niveau = "Faible"
    raisons = []
    if nb_alertes:
        raisons.append(f"{nb_alertes} alerte(s)")
    if crit:
        raisons.append(f"{crit} parcelle(s) à risque critique")
    if eleve:
        raisons.append(f"{eleve} parcelle(s) à risque élevé")
    if enjeu_eleve:
        raisons.append(f"{enjeu_eleve} site(s) à enjeu foncier élevé")
    if pap_vulnerables:
        raisons.append(f"{pap_vulnerables} PAP vulnérable(s)")
    if len(paps) - pap_payes > 0:
        raisons.append(f"{len(paps) - pap_payes} PAP non payé(s)")
    if plaintes_ouvertes:
        raisons.append(f"{plaintes_ouvertes} plainte(s) ouverte(s)")
    if sites and avancement < 25:
        raisons.append("avancement inférieur à 25 %")

    # Lots
    lot_rows = []
    lots = (
        db.query(DaoLot)
        .filter(DaoLot.dao_id == dao_id)
        .order_by(DaoLot.ordre, DaoLot.numero)
        .all()
    )
    lot_site_ids: dict[int, set[int]] = {}
    for link in links:
        if link.dao_lot_id:
            lot_site_ids.setdefault(link.dao_lot_id, set()).add(link.site_id)
    used_lot_sites: set[int] = set()
    for lot in lots:
        lsite_ids = lot_site_ids.get(lot.id, set())
        used_lot_sites |= lsite_ids
        lot_rows.append(
            {
                "id": lot.id,
                "numero": lot.numero,
                "libelle": lot.libelle,
                "ordre": lot.ordre,
                "nb_sites": len(lsite_ids),
                "nb_parcelles": sum(1 for p in parcelles if p.site_id in lsite_ids),
                "nb_paps": sum(
                    1 for a in paps if parc_by_id.get(a.parcelle_id, None)
                    and parc_by_id[a.parcelle_id].site_id in lsite_ids
                ),
            }
        )
    sans_lot_sites = {sid for sid in site_ids if sid not in used_lot_sites}
    if sans_lot_sites:
        lot_rows.append(
            {
                "id": None,
                "numero": "Sans lot",
                "libelle": None,
                "ordre": 9999,
                "nb_sites": len(sans_lot_sites),
                "nb_parcelles": sum(1 for p in parcelles if p.site_id in sans_lot_sites),
                "nb_paps": sum(
                    1 for a in paps if parc_by_id.get(a.parcelle_id, None)
                    and parc_by_id[a.parcelle_id].site_id in sans_lot_sites
                ),
            }
        )

    lot_by_site: dict[int, str] = {}
    for link in links:
        if link.dao_lot_id:
            lot_by_site[link.site_id] = (
                link.dao_lot.numero if link.dao_lot else link.lot
            )

    sites_rows = []
    for s in sites:
        site_av = float(avancement_map.get(s.id, 0) or 0)
        pcts = pct_par_site.get(s.id) or []
        if site_av == 0 and pcts and any(v > 0 for v in pcts):
            site_av = sum(pcts) / len(pcts)
        sites_rows.append(
            {
                "id": s.id,
                "code": s.code,
                "nom": s.nom,
                "zone": s.zone,
                "enjeu_foncier": s.enjeu_foncier,
                "lot": lot_by_site.get(s.id, "Sans lot"),
                "avancement_pct": round(site_av, 1),
                "nb_parcelles": nb_parc_site.get(s.id, 0),
                "nb_paps": nb_pap_site.get(s.id, 0),
                "nb_alertes": alertes_site.get(s.id, 0),
            }
        )

    pap_rows = [
        {
            "id": a.id,
            "code_pap": a.code_pap,
            "nom": a.nom,
            "parcelle_id": a.parcelle_id,
            "parcelle_code": parc_by_id[a.parcelle_id].code_parcelle
            if a.parcelle_id in parc_by_id
            else None,
            "categorie_nes5": a.categorie_nes5,
            "vulnerable": a.vulnerable,
            "paiement_effectif": a.paiement_effectif,
            "total": float(a.total or 0),
            "statut_plainte": a.statut_plainte,
        }
        for a in paps
    ]

    return {
        "dao": {
            "id": dao.id,
            "numero": dao.numero,
            "intitule": dao.intitule,
            "zone": dao.zone,
            "programme": dao.programme,
            "statut_contrat": dao.statut_contrat,
            "montant_usd": float(dao.montant_usd or 0),
            "date_lancement_prevue": dao.date_lancement_prevue,
            "date_remise_offres": dao.date_remise_offres,
            "date_signature_contrat": dao.date_signature_contrat,
            "duree_travaux": dao.duree_travaux,
        },
        "avancement_pct": avancement,
        "criticite": {"niveau": niveau, "score": score, "raisons": raisons},
        "nb_sites": len(sites),
        "nb_parcelles": len(parcelles),
        "nb_paps": len(paps),
        "nb_lots": len(lots),
        "nb_alertes": nb_alertes,
        "surface_projet_m2": float(
            sum(float(p.superficie_projet_m2 or 0) for p in parcelles)
        ),
        "nature": nature,
        "par_statut_juridique": par_statut,
        "par_circuit": par_circuit,
        "paps": {
            "total": len(paps),
            "payes": pap_payes,
            "vulnerables": pap_vulnerables,
            "montant_total": float(sum(float(a.total or 0) for a in paps)),
            "liste": pap_rows,
        },
        "lots": lot_rows,
        "sites": sites_rows,
    }


@router.get("/alertes")
def alertes(
    site_id: int | None = None, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    return get_alertes(db, site_id=site_id)

