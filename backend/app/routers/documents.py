from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, DocumentSource
from ..schemas import DocumentCreate, DocumentOut
from ..services.audit import log_action

router = APIRouter(prefix="/api/documents", tags=["document"])


@router.get("", response_model=list[DocumentOut])
def list_documents(
    entite: str | None = None,
    entite_id: int | None = None,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(DocumentSource)
    if entite:
        query = query.filter(DocumentSource.entite == entite)
    if entite_id:
        query = query.filter(DocumentSource.entite_id == entite_id)
    return query.order_by(DocumentSource.created_at.desc()).all()


@router.post("", response_model=DocumentOut, status_code=201)
def create_document(
    payload: DocumentCreate, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    d = DocumentSource(**payload.model_dump())
    db.add(d)
    db.commit()
    db.refresh(d)
    log_action(db, user, "CREATE", "document_source", d.id, d.fichier)
    return d


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    d = db.get(DocumentSource, doc_id)
    if not d:
        raise HTTPException(status_code=404, detail="Document introuvable")
    db.delete(d)
    db.commit()
    log_action(db, user, "DELETE", "document_source", doc_id)
