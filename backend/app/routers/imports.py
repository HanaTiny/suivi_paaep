from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_editor
from ..models import AppUser
from ..services.audit import log_action
from ..services.import_foncier import import_workbook

router = APIRouter(prefix="/api/imports", tags=["imports"])


@router.post("/foncier")
async def import_foncier(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    """Importe un ou plusieurs classeurs de suivi foncier (Sites/Parcelles/PAP)."""
    if not files:
        raise HTTPException(status_code=400, detail="Aucun fichier fourni")
    results = []
    for f in files:
        name = f.filename or "classeur.xlsx"
        if not name.lower().endswith((".xlsx", ".xlsm")):
            raise HTTPException(status_code=400, detail=f"Format non supporte : {name}")
        content = await f.read()
        try:
            results.append(import_workbook(db, name, content))
        except Exception as exc:  # noqa: BLE001
            db.rollback()
            raise HTTPException(status_code=400, detail=f"{name} : {exc}") from exc
    total = {
        "fichiers": len(results),
        "sites": sum(r["sites"] for r in results),
        "parcelles": sum(r["parcelles"] for r in results),
        "paps": sum(r["paps"] for r in results),
        "daos": sum(r.get("daos", 0) for r in results),
        "details": results,
    }
    log_action(db, user, "IMPORT", "import_foncier", None, str(total))
    return total
