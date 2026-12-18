from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, Dao, DaoSite, Pap, ParcellePap, RefStatutJuridique, Site
from ..schemas import ParcelleCreate, ParcelleOut
from ..services.audit import log_action
from .parcelle_etapes import generate_etapes

router = APIRouter(prefix="/api/parcelles", tags=["parcelle"])


def _apply_referentiel(db: Session, p: ParcellePap) -> None:
    """Derive nature du bien et circuit a partir du statut juridique."""
    if not p.statut_juridique:
        return
    ref = (
        db.query(RefStatutJuridique)
        .filter(RefStatutJuridique.statut == p.statut_juridique)
        .first()
    )
    if ref:
        p.nature_bien = ref.nature_bien
        p.circuit = ref.circuit


def _enrich(db: Session, parcelles: list[ParcellePap]) -> list[ParcellePap]:
    if not parcelles:
        return parcelles
    site_names = dict(db.query(Site.id, Site.nom).all())
    counts = dict(
        db.query(Pap.parcelle_id, func.count(Pap.id))
        .filter(Pap.parcelle_id.in_([p.id for p in parcelles]))
        .group_by(Pap.parcelle_id)
        .all()
    )
    dao_ids = [p.dao_id for p in parcelles if p.dao_id]
    daos: dict[int, Dao] = {}
    if dao_ids:
        daos = {d.id: d for d in db.query(Dao).filter(Dao.id.in_(dao_ids)).all()}
    for p in parcelles:
        p.site_nom = site_names.get(p.site_id)
        p.nb_pap_reelles = counts.get(p.id, 0)
        dao = daos.get(p.dao_id)
        p.dao_numero = dao.numero if dao else None
        p.dao_intitule = dao.intitule if dao else None
    return parcelles


@router.get("", response_model=list[ParcelleOut])
def list_parcelles(
    site_id: int | None = None,
    dao_id: int | None = None,
    q: str | None = None,
    statut_juridique: str | None = None,
    circuit: str | None = None,
    niveau_risque: str | None = None,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(ParcellePap)
    if site_id:
        query = query.filter(ParcellePap.site_id == site_id)
    if dao_id:
        site_ids = [
            r[0]
            for r in db.query(DaoSite.site_id).filter(DaoSite.dao_id == dao_id).all()
        ]
        if site_ids:
            query = query.filter(
                or_(ParcellePap.dao_id == dao_id, ParcellePap.site_id.in_(site_ids))
            )
        else:
            query = query.filter(ParcellePap.dao_id == dao_id)
    if statut_juridique:
        query = query.filter(ParcellePap.statut_juridique == statut_juridique)
    if circuit:
        query = query.filter(ParcellePap.circuit == circuit)
    if niveau_risque:
        query = query.filter(ParcellePap.niveau_risque == niveau_risque)
    if q:
        term = f"%{q}%"
        query = query.filter(
            ParcellePap.code_parcelle.ilike(term)
            | ParcellePap.numero_ep.ilike(term)
            | ParcellePap.proprietaire.ilike(term)
            | ParcellePap.nom_propriete.ilike(term)
            | ParcellePap.reference_titre.ilike(term)
            | ParcellePap.nom_propriete.ilike(term)
        )
    return _enrich(db, query.order_by(ParcellePap.code_parcelle, ParcellePap.numero_ep).all())


@router.post("", response_model=ParcelleOut, status_code=201)
def create_parcelle(
    payload: ParcelleCreate, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    if payload.site_id and not db.get(Site, payload.site_id):
        raise HTTPException(status_code=404, detail="Site introuvable")
    existing = None
    if payload.code_parcelle:
        existing = (
            db.query(ParcellePap)
            .filter(ParcellePap.code_parcelle == payload.code_parcelle)
            .first()
        )
    if existing:
        data = payload.model_dump(exclude_unset=True)
        for k, v in data.items():
            if k == "code_parcelle":
                continue
            setattr(existing, k, v)
        _apply_referentiel(db, existing)
        db.flush()
        generate_etapes(db, existing)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=409, detail="Reference de parcelle deja utilisee.")
        db.refresh(existing)
        log_action(db, user, "UPDATE", "parcelle_pap", existing.id, existing.code_parcelle or existing.numero_ep)
        return _enrich(db, [existing])[0]
    p = ParcellePap(**payload.model_dump())
    _apply_referentiel(db, p)
    db.add(p)
    db.flush()
    generate_etapes(db, p)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Reference de parcelle deja utilisee.")
    db.refresh(p)
    log_action(db, user, "CREATE", "parcelle_pap", p.id, p.code_parcelle or p.numero_ep)
    return _enrich(db, [p])[0]


@router.get("/{parcelle_id}", response_model=ParcelleOut)
def get_parcelle(
    parcelle_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    p = db.get(ParcellePap, parcelle_id)
    if not p:
        raise HTTPException(status_code=404, detail="Parcelle introuvable")
    return _enrich(db, [p])[0]


@router.put("/{parcelle_id}", response_model=ParcelleOut)
def update_parcelle(
    parcelle_id: int,
    payload: ParcelleCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    p = db.get(ParcellePap, parcelle_id)
    if not p:
        raise HTTPException(status_code=404, detail="Parcelle introuvable")
    data = payload.model_dump(exclude_unset=True)
    new_code = data.get("code_parcelle")
    if new_code and new_code != p.code_parcelle:
        existing = (
            db.query(ParcellePap)
            .filter(ParcellePap.code_parcelle == new_code, ParcellePap.id != parcelle_id)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"La référence « {new_code} » est déjà utilisee (parcelle #{existing.id}).",
            )
    for k, v in data.items():
        setattr(p, k, v)
    _apply_referentiel(db, p)
    db.flush()
    generate_etapes(db, p)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Reference de parcelle deja utilisee.")
    db.refresh(p)
    log_action(db, user, "UPDATE", "parcelle_pap", p.id, p.code_parcelle or p.numero_ep)
    return _enrich(db, [p])[0]


@router.delete("/{parcelle_id}", status_code=204)
def delete_parcelle(
    parcelle_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    p = db.get(ParcellePap, parcelle_id)
    if not p:
        raise HTTPException(status_code=404, detail="Parcelle introuvable")
    db.delete(p)
    db.commit()
    log_action(db, user, "DELETE", "parcelle_pap", parcelle_id)
