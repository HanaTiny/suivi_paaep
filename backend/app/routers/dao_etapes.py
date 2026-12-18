from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, Dao, DaoEtape
from ..schemas import DaoEtapeCreate, DaoEtapeOut, DaoEtapeUpdate
from ..services.audit import log_action

router = APIRouter(prefix="/api", tags=["dao-etapes"])

STATUTS = {"a_initier", "en_cours", "bloque", "termine"}
PRIORITES = {"Critique", "Haute", "Normale"}


def _enrich(etape: DaoEtape) -> DaoEtape:
    children = etape.sous_actions or []
    etape.nb_sous_actions = len(children)
    etape.nb_terminees = sum(1 for c in children if c.statut == "termine")
    etape.pct_avancement = (
        round(100.0 * etape.nb_terminees / etape.nb_sous_actions, 1) if children else None
    )
    return etape


def _get_dao(db: Session, dao_id: int) -> Dao:
    dao = db.get(Dao, dao_id)
    if not dao:
        raise HTTPException(status_code=404, detail="DAO introuvable")
    return dao


@router.get("/daos/{dao_id}/etapes", response_model=list[DaoEtapeOut])
def list_etapes(
    dao_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    _get_dao(db, dao_id)
    etapes = (
        db.query(DaoEtape)
        .filter(DaoEtape.dao_id == dao_id, DaoEtape.parent_id.is_(None))
        .order_by(DaoEtape.ordre, DaoEtape.id)
        .all()
    )
    return [_enrich(e) for e in etapes]


@router.get("/daos/{dao_id}/etapes/resume")
def resume_etapes(
    dao_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    _get_dao(db, dao_id)
    rows = (
        db.query(DaoEtape.statut, func.count(DaoEtape.id))
        .filter(DaoEtape.dao_id == dao_id)
        .group_by(DaoEtape.statut)
        .all()
    )
    par_statut = {k or "a_initier": v for k, v in rows}
    total = sum(par_statut.values())
    termines = par_statut.get("termine", 0)
    return {
        "total": total,
        "par_statut": par_statut,
        "pct_avancement": round(100.0 * termines / total, 1) if total else 0,
        "critiques_ouvertes": db.query(func.count(DaoEtape.id))
        .filter(
            DaoEtape.dao_id == dao_id,
            DaoEtape.priorite == "Critique",
            DaoEtape.statut != "termine",
        )
        .scalar(),
    }


@router.post("/daos/{dao_id}/etapes", response_model=DaoEtapeOut, status_code=201)
def create_etape(
    dao_id: int,
    payload: DaoEtapeCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    _get_dao(db, dao_id)
    if payload.parent_id is not None:
        parent = db.get(DaoEtape, payload.parent_id)
        if not parent or parent.dao_id != dao_id:
            raise HTTPException(status_code=404, detail="Etape parente introuvable")
        if parent.parent_id is not None:
            raise HTTPException(status_code=400, detail="Seuls deux niveaux sont autorises")
    etape = DaoEtape(**payload.model_dump(), dao_id=dao_id)
    db.add(etape)
    db.commit()
    db.refresh(etape)
    log_action(db, user, "CREATE", "dao_etape", etape.id, etape.libelle)
    return _enrich(etape)


@router.put("/etapes-dao/{etape_id}", response_model=DaoEtapeOut)
def update_etape(
    etape_id: int,
    payload: DaoEtapeUpdate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    etape = db.get(DaoEtape, etape_id)
    if not etape:
        raise HTTPException(status_code=404, detail="Etape introuvable")
    data = payload.model_dump(exclude_unset=True)
    if data.get("statut") and data["statut"] not in STATUTS:
        raise HTTPException(status_code=400, detail="Statut invalide")
    if data.get("priorite") and data["priorite"] not in PRIORITES:
        raise HTTPException(status_code=400, detail="Priorite invalide")
    for k, v in data.items():
        setattr(etape, k, v)
    db.commit()
    db.refresh(etape)
    log_action(db, user, "UPDATE", "dao_etape", etape.id, etape.libelle)
    return _enrich(etape)


@router.delete("/etapes-dao/{etape_id}", status_code=204)
def delete_etape(
    etape_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    etape = db.get(DaoEtape, etape_id)
    if not etape:
        raise HTTPException(status_code=404, detail="Etape introuvable")
    db.delete(etape)
    db.commit()
    log_action(db, user, "DELETE", "dao_etape", etape_id)
