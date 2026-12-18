from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, RecensementCel
from ..schemas import RecensementCreate, RecensementOut
from ..services.audit import log_action

router = APIRouter(prefix="/api/recensements", tags=["recensement"])


@router.get("", response_model=list[RecensementOut])
def list_recensements(
    site_id: int | None = None, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    query = db.query(RecensementCel)
    if site_id:
        query = query.filter(RecensementCel.site_id == site_id)
    return query.order_by(RecensementCel.date_derniere_mission.desc().nullslast()).all()


@router.post("", response_model=RecensementOut, status_code=201)
def create_recensement(
    payload: RecensementCreate, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    r = RecensementCel(**payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    log_action(db, user, "CREATE", "recensement_cel", r.id)
    return r


@router.put("/{rec_id}", response_model=RecensementOut)
def update_recensement(
    rec_id: int,
    payload: RecensementCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    r = db.get(RecensementCel, rec_id)
    if not r:
        raise HTTPException(status_code=404, detail="Recensement introuvable")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(r, k, v)
    db.commit()
    db.refresh(r)
    log_action(db, user, "UPDATE", "recensement_cel", r.id)
    return r


@router.delete("/{rec_id}", status_code=204)
def delete_recensement(
    rec_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    r = db.get(RecensementCel, rec_id)
    if not r:
        raise HTTPException(status_code=404, detail="Recensement introuvable")
    db.delete(r)
    db.commit()
    log_action(db, user, "DELETE", "recensement_cel", rec_id)
