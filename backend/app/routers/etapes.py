from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, SiteEtape
from ..schemas import EtapeOut, EtapeUpdate
from ..services.audit import log_action

router = APIRouter(prefix="/api/etapes", tags=["etape"])


@router.put("/{etape_id}", response_model=EtapeOut)
def update_etape(
    etape_id: int,
    payload: EtapeUpdate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    etape = db.get(SiteEtape, etape_id)
    if not etape:
        raise HTTPException(status_code=404, detail="Etape introuvable")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(etape, k, v)
    db.commit()
    db.refresh(etape)
    log_action(db, user, "UPDATE", "site_etape", etape.id, etape.libelle)
    return etape


@router.delete("/{etape_id}", status_code=204)
def delete_etape(
    etape_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    etape = db.get(SiteEtape, etape_id)
    if not etape:
        raise HTTPException(status_code=404, detail="Etape introuvable")
    db.delete(etape)
    db.commit()
    log_action(db, user, "DELETE", "site_etape", etape_id)
