from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, DaoSite, Pap, ParcellePap, Site
from ..schemas import PapCreate, PapOut
from ..services.audit import log_action

router = APIRouter(prefix="/api/paps", tags=["pap"])


def _recompute_total(pap: Pap) -> None:
    parts = [
        pap.indemnite_cae,
        pap.complement_pr,
        pap.assistance_prms,
    ]
    vals = [float(v) for v in parts if v is not None]
    if vals:
        pap.total = sum(vals)


def _enrich(db: Session, paps: list[Pap]) -> list[Pap]:
    if not paps:
        return paps
    ids = [p.parcelle_id for p in paps if p.parcelle_id]
    info: dict[int, tuple] = {}
    if ids:
        rows = (
            db.query(ParcellePap.id, ParcellePap.code_parcelle, ParcellePap.site_id, Site.nom)
            .outerjoin(Site, Site.id == ParcellePap.site_id)
            .filter(ParcellePap.id.in_(ids))
            .all()
        )
        info = {r[0]: (r[1], r[2], r[3]) for r in rows}
    for p in paps:
        code, site_id, site_nom = info.get(p.parcelle_id, (None, None, None))
        p.parcelle_code = code
        p.site_id = site_id
        p.site_nom = site_nom
    return paps


def _refresh_parcelle_nb_pap(db: Session, parcelle_id: int | None) -> None:
    if not parcelle_id:
        return
    n = db.query(func.count(Pap.id)).filter(Pap.parcelle_id == parcelle_id).scalar()
    parcelle = db.get(ParcellePap, parcelle_id)
    if parcelle:
        parcelle.nb_pap = n


@router.get("", response_model=list[PapOut])
def list_paps(
    parcelle_id: int | None = None,
    site_id: int | None = None,
    dao_id: int | None = None,
    q: str | None = None,
    vulnerable: str | None = None,
    statut_plainte: str | None = None,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(Pap)
    if parcelle_id:
        query = query.filter(Pap.parcelle_id == parcelle_id)
    if site_id:
        query = query.join(ParcellePap, ParcellePap.id == Pap.parcelle_id).filter(
            ParcellePap.site_id == site_id
        )
    if dao_id:
        site_ids = [
            r[0]
            for r in db.query(DaoSite.site_id).filter(DaoSite.dao_id == dao_id).all()
        ]
        p_query = db.query(ParcellePap.id)
        if site_ids:
            p_query = p_query.filter(
                or_(ParcellePap.dao_id == dao_id, ParcellePap.site_id.in_(site_ids))
            )
        else:
            p_query = p_query.filter(ParcellePap.dao_id == dao_id)
        parcelle_ids = [r[0] for r in p_query.all()]
        query = query.filter(Pap.parcelle_id.in_(parcelle_ids))
    if vulnerable:
        query = query.filter(Pap.vulnerable == vulnerable)
    if statut_plainte:
        query = query.filter(Pap.statut_plainte == statut_plainte)
    if q:
        term = f"%{q}%"
        query = query.filter(Pap.nom.ilike(term) | Pap.code_pap.ilike(term))
    return _enrich(db, query.order_by(Pap.code_pap, Pap.nom).all())


@router.post("", response_model=PapOut, status_code=201)
def create_pap(
    payload: PapCreate, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    if payload.parcelle_id and not db.get(ParcellePap, payload.parcelle_id):
        raise HTTPException(status_code=404, detail="Parcelle introuvable")
    p = Pap(**payload.model_dump())
    _recompute_total(p)
    db.add(p)
    db.flush()
    _refresh_parcelle_nb_pap(db, p.parcelle_id)
    db.commit()
    db.refresh(p)
    log_action(db, user, "CREATE", "pap", p.id, p.code_pap or p.nom)
    return _enrich(db, [p])[0]


@router.get("/{pap_id}", response_model=PapOut)
def get_pap(pap_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    p = db.get(Pap, pap_id)
    if not p:
        raise HTTPException(status_code=404, detail="PAP introuvable")
    return _enrich(db, [p])[0]


@router.put("/{pap_id}", response_model=PapOut)
def update_pap(
    pap_id: int,
    payload: PapCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    p = db.get(Pap, pap_id)
    if not p:
        raise HTTPException(status_code=404, detail="PAP introuvable")
    old_parcelle = p.parcelle_id
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    _recompute_total(p)
    _refresh_parcelle_nb_pap(db, old_parcelle)
    _refresh_parcelle_nb_pap(db, p.parcelle_id)
    db.commit()
    db.refresh(p)
    log_action(db, user, "UPDATE", "pap", p.id, p.code_pap or p.nom)
    return _enrich(db, [p])[0]


@router.delete("/{pap_id}", status_code=204)
def delete_pap(
    pap_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    p = db.get(Pap, pap_id)
    if not p:
        raise HTTPException(status_code=404, detail="PAP introuvable")
    parcelle_id = p.parcelle_id
    db.delete(p)
    db.flush()
    _refresh_parcelle_nb_pap(db, parcelle_id)
    db.commit()
    log_action(db, user, "DELETE", "pap", pap_id)
