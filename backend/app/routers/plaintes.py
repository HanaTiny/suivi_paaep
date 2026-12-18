from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, PlainteMgp
from ..schemas import PlainteCreate, PlainteOut
from ..services.audit import log_action

router = APIRouter(prefix="/api/plaintes", tags=["plainte"])


@router.get("", response_model=list[PlainteOut])
def list_plaintes(
    site_id: int | None = None,
    statut: str | None = None,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(PlainteMgp)
    if site_id:
        query = query.filter(PlainteMgp.site_id == site_id)
    if statut:
        query = query.filter(PlainteMgp.statut_traitement == statut)
    return query.order_by(PlainteMgp.date_depot.desc().nullslast()).all()


@router.post("", response_model=PlainteOut, status_code=201)
def create_plainte(
    payload: PlainteCreate, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    p = PlainteMgp(**payload.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    log_action(db, user, "CREATE", "plainte_mgp", p.id, p.objet)
    return p


@router.put("/{plainte_id}", response_model=PlainteOut)
def update_plainte(
    plainte_id: int,
    payload: PlainteCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    p = db.get(PlainteMgp, plainte_id)
    if not p:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    log_action(db, user, "UPDATE", "plainte_mgp", p.id, p.objet)
    return p


@router.delete("/{plainte_id}", status_code=204)
def delete_plainte(
    plainte_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    p = db.get(PlainteMgp, plainte_id)
    if not p:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    db.delete(p)
    db.commit()
    log_action(db, user, "DELETE", "plainte_mgp", plainte_id)
