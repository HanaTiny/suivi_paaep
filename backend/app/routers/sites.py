from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, Commune, DaoSite, District, Pap, ParcellePap, ProcedureEtapeModele, Region, Site, SiteEtape
from ..schemas import DaoOut, EtapeOut, SiteCreate, SiteDetail, SiteOut, SiteUpdate
from ..services.alertes import alertes_par_site, get_alertes
from ..services.audit import log_action

router = APIRouter(prefix="/api/sites", tags=["site"])


def _avancement_map(db: Session) -> dict[int, float]:
    rows = db.execute(text("SELECT site_id, avancement_pct FROM suivi.v_site_avancement")).all()
    return {r[0]: float(r[1] or 0) for r in rows}


def enrich(db: Session, sites: list[Site]) -> list[Site]:
    av = _avancement_map(db)
    alerts = alertes_par_site(db)
    ids = [s.id for s in sites]
    parc_counts: dict[int, int] = {}
    pap_counts: dict[int, int] = {}
    if ids:
        parc_counts = dict(
            db.query(ParcellePap.site_id, func.count(ParcellePap.id))
            .filter(ParcellePap.site_id.in_(ids))
            .group_by(ParcellePap.site_id)
            .all()
        )
        pap_counts = dict(
            db.query(ParcellePap.site_id, func.count(Pap.id))
            .join(Pap, Pap.parcelle_id == ParcellePap.id)
            .filter(ParcellePap.site_id.in_(ids))
            .group_by(ParcellePap.site_id)
            .all()
        )
    for s in sites:
        s.avancement_pct = av.get(s.id, 0.0)
        s.nb_alertes = alerts.get(s.id, 0)
        s.nb_parcelles_reelles = parc_counts.get(s.id, 0)
        s.nb_pap = pap_counts.get(s.id, 0)
    return sites


@router.get("", response_model=list[SiteOut])
def list_sites(
    q: str | None = None,
    region_id: int | None = None,
    district_id: int | None = None,
    statut_foncier: str | None = None,
    zone: str | None = None,
    dao_id: int | None = None,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(Site)
    if q:
        query = query.filter(Site.nom.ilike(f"%{q}%") | Site.ville_district.ilike(f"%{q}%"))
    if region_id:
        query = query.filter(Site.region_id == region_id)
    if district_id:
        query = query.filter(Site.district_id == district_id)
    if statut_foncier:
        query = query.filter(Site.statut_foncier == statut_foncier)
    if zone:
        query = query.filter(Site.zone == zone)
    if dao_id:
        query = query.join(DaoSite, DaoSite.site_id == Site.id).filter(DaoSite.dao_id == dao_id)
    return enrich(db, query.order_by(Site.nom).all())


@router.get("/geojson")
def sites_geojson(
    region_id: int | None = None,
    enjeu_foncier: str | None = None,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(Site).filter(Site.latitude.isnot(None), Site.longitude.isnot(None))
    if region_id:
        query = query.filter(Site.region_id == region_id)
    if enjeu_foncier:
        query = query.filter(Site.enjeu_foncier == enjeu_foncier)
    sites = enrich(db, query.all())
    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [s.longitude, s.latitude]},
            "properties": {
                "id": s.id,
                "nom": s.nom,
                "code": s.code,
                "zone": s.zone,
                "enjeu_foncier": s.enjeu_foncier,
                "avancement_pct": s.avancement_pct,
                "nb_alertes": s.nb_alertes,
            },
        }
        for s in sites
    ]
    return {"type": "FeatureCollection", "features": features}


@router.post("", response_model=SiteOut, status_code=201)
def create_site(
    payload: SiteCreate, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    site = Site(**payload.model_dump())
    db.add(site)
    db.commit()
    db.refresh(site)
    log_action(db, user, "CREATE", "site", site.id, site.nom)
    return enrich(db, [site])[0]


@router.get("/{site_id}", response_model=SiteDetail)
def get_site(site_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    site = db.get(Site, site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site introuvable")
    enrich(db, [site])
    region = db.get(Region, site.region_id) if site.region_id else None
    district = db.get(District, site.district_id) if site.district_id else None
    commune = db.get(Commune, site.commune_id) if site.commune_id else None
    daos = (
        db.query(DaoSite)
        .filter(DaoSite.site_id == site_id)
        .all()
    )
    dao_list = []
    for link in daos:
        dao = link.dao
        if dao:
            d = DaoOut.model_validate(dao)
            d.nb_sites = db.query(DaoSite).filter(DaoSite.dao_id == dao.id).count()
            dao_list.append(d)
    return SiteDetail(
        id=site.id,
        code=site.code,
        nom=site.nom,
        zone=site.zone,
        composante=site.composante,
        ville_district=site.ville_district,
        ouvrage=site.ouvrage,
        region_id=site.region_id,
        district_id=site.district_id,
        commune_id=site.commune_id,
        latitude=site.latitude,
        longitude=site.longitude,
        statut_foncier=site.statut_foncier,
        procedure_type_id=site.procedure_type_id,
        enjeu_foncier=site.enjeu_foncier,
        date_besoin_liberation=site.date_besoin_liberation,
        justification_date_besoin=site.justification_date_besoin,
        statut_pr=site.statut_pr,
        date_butoir=site.date_butoir,
        dup_reference=site.dup_reference,
        cessibilite_reference=site.cessibilite_reference,
        cae_reference=site.cae_reference,
        alerte=site.alerte,
        responsable=site.responsable,
        nb_parcelles=site.nb_parcelles,
        surface_totale_m2=site.surface_totale_m2,
        observations=site.observations,
        observations_blocages=site.observations_blocages,
        avancement_pct=site.avancement_pct,
        nb_alertes=site.nb_alertes,
        nb_pap=getattr(site, "nb_pap", 0),
        nb_parcelles_reelles=getattr(site, "nb_parcelles_reelles", 0),
        region_nom=region.nom if region else None,
        district_nom=district.nom if district else None,
        commune_nom=commune.nom if commune else None,
        procedure=site.procedure_type.libelle if site.procedure_type else None,
        etapes=[EtapeOut.model_validate(e) for e in site.etapes],
        daos=dao_list,
    )


@router.put("/{site_id}", response_model=SiteOut)
def update_site(
    site_id: int,
    payload: SiteUpdate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    site = db.get(Site, site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site introuvable")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(site, k, v)
    db.commit()
    db.refresh(site)
    log_action(db, user, "UPDATE", "site", site.id, site.nom)
    return enrich(db, [site])[0]


@router.delete("/{site_id}", status_code=204)
def delete_site(
    site_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    site = db.get(Site, site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site introuvable")
    db.delete(site)
    db.commit()
    log_action(db, user, "DELETE", "site", site_id, site.nom)


@router.post("/{site_id}/generer-etapes", response_model=SiteDetail)
def generer_etapes(
    site_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    site = db.get(Site, site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site introuvable")
    if not site.procedure_type_id:
        raise HTTPException(status_code=400, detail="Aucune procedure applicable definie sur le site")
    modeles = (
        db.query(ProcedureEtapeModele)
        .filter(ProcedureEtapeModele.procedure_type_id == site.procedure_type_id)
        .order_by(ProcedureEtapeModele.ordre)
        .all()
    )
    if not modeles:
        raise HTTPException(status_code=400, detail="Le modele de procedure ne contient aucune etape")
    db.query(SiteEtape).filter(SiteEtape.site_id == site_id).delete()
    for m in modeles:
        db.add(
            SiteEtape(
                site_id=site_id,
                procedure_etape_modele_id=m.id,
                ordre=m.ordre,
                libelle=m.libelle,
                statut="a_initier",
            )
        )
    db.commit()
    log_action(db, user, "GENERATE", "site_etape", site_id, f"{len(modeles)} etapes generees")
    return get_site(site_id, db, user)


@router.get("/{site_id}/alertes")
def site_alertes(site_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    return get_alertes(db, site_id=site_id)


@router.delete("/{site_id}/daos/{dao_id}", status_code=204)
def detach_dao(
    site_id: int, dao_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    n = (
        db.query(DaoSite)
        .filter(DaoSite.site_id == site_id, DaoSite.dao_id == dao_id)
        .delete()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Association introuvable")
    db.commit()
    log_action(db, user, "UNLINK", "dao_site", None, f"Site {site_id} <-/-> DAO {dao_id}")
