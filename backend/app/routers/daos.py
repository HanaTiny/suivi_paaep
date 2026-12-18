import re
from datetime import date, datetime
from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import AppUser, Dao, DaoLot, DaoSite, Site
from ..schemas import (
    DaoCreate,
    DaoLotCreate,
    DaoLotOut,
    DaoLotUpdate,
    DaoOut,
    DaoRattachementUpdate,
    DaoSiteLink,
    DaoUpdate,
    SiteOut,
)
from ..services.audit import log_action
from ..services.duree import format_duree, parse_duree_mois

router = APIRouter(prefix="/api/daos", tags=["dao"])

XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Colonnes du modele / export Excel
DAO_COLONNES = [
    "N°",
    "Intitulé",
    "Montant (M USD)",
    "Lancement prévu",
    "Lancement réel",
    "Remise des offres",
    "Signature du contrat",
    "Durée des travaux",
    "Statut du contrat",
    "Liste des sites",
]

STATUT_LABELS = {
    "a_lancer": "À lancer",
    "en_cours": "En cours",
    "signe": "Signé",
    "termine": "Terminé",
    "annule": "Annulé",
    "offres_remises": "Offre remise",
}
LABEL_TO_CODE = {v.lower(): k for k, v in STATUT_LABELS.items()}


def _to_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _to_statut(value):
    if not value:
        return None
    text = str(value).strip()
    if text in STATUT_LABELS:
        return text
    return LABEL_TO_CODE.get(text.lower(), "a_lancer")


def _dao_row(dao: Dao) -> list:
    sites = ", ".join(link.site.nom for link in dao.sites if link.site)
    return [
        dao.numero,
        dao.intitule,
        float(dao.montant_usd) if dao.montant_usd is not None else None,
        dao.date_lancement_prevue,
        dao.date_lancement_reelle,
        dao.date_remise_offres,
        dao.date_signature_contrat,
        dao.duree_travaux,
        STATUT_LABELS.get(dao.statut_contrat, dao.statut_contrat),
        sites,
    ]


def _build_workbook(rows: list[list]) -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "DAO"
    ws.append(DAO_COLONNES)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append(row)
    widths = [12, 40, 16, 16, 16, 18, 20, 24, 18, 40]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def _with_counts(db: Session, daos: list[Dao]) -> list[Dao]:
    counts = dict(db.query(DaoSite.dao_id, func.count(DaoSite.id)).group_by(DaoSite.dao_id).all())
    for d in daos:
        d.nb_sites = counts.get(d.id, 0)
    return daos


def _sync_duree(dao: Dao) -> None:
    """Normalise la duree saisie en total de mois (annees+mois / mois / annees)."""
    dao.duree_travaux_mois = parse_duree_mois(dao.duree_travaux)


@router.get("", response_model=list[DaoOut])
def list_daos(
    q: str | None = None,
    zone: str | None = None,
    programme: str | None = None,
    statut_contrat: str | None = None,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(Dao)
    if q:
        query = query.filter(Dao.numero.ilike(f"%{q}%") | Dao.intitule.ilike(f"%{q}%"))
    if zone:
        query = query.filter(Dao.zone == zone)
    if programme:
        query = query.filter(Dao.programme == programme)
    if statut_contrat:
        query = query.filter(Dao.statut_contrat == statut_contrat)
    return _with_counts(db, query.order_by(Dao.numero).all())


@router.post("", response_model=DaoOut, status_code=201)
def create_dao(
    payload: DaoCreate, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    dao = Dao(**payload.model_dump())
    _sync_duree(dao)
    db.add(dao)
    db.commit()
    db.refresh(dao)
    log_action(db, user, "CREATE", "dao", dao.id, f"DAO {dao.numero}")
    return dao


@router.get("/modele.xlsx")
def modele_dao(_: AppUser = Depends(get_current_user)):
    empty_rows = [[None] * len(DAO_COLONNES) for _ in range(5)]
    buffer = _build_workbook(empty_rows)
    return StreamingResponse(
        buffer,
        media_type=XLSX_MEDIA,
        headers={"Content-Disposition": "attachment; filename=modele_dao.xlsx"},
    )


@router.get("/export.xlsx")
def export_daos(db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    daos = db.query(Dao).order_by(Dao.numero).all()
    buffer = _build_workbook([_dao_row(d) for d in daos])
    return StreamingResponse(
        buffer,
        media_type=XLSX_MEDIA,
        headers={"Content-Disposition": "attachment; filename=daos.xlsx"},
    )


@router.post("/import")
async def import_daos(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    content = await file.read()
    try:
        wb = load_workbook(BytesIO(content), data_only=True)
    except Exception:
        raise HTTPException(status_code=400, detail="Fichier Excel illisible")

    ws = wb.active
    created = 0
    sites_created = 0
    errors: list[str] = []

    for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if row is None or all(c is None for c in row):
            continue
        numero = str(row[0]).strip() if len(row) > 0 and row[0] is not None else ""
        intitule = str(row[1]).strip() if len(row) > 1 and row[1] is not None else ""
        if not numero or not intitule:
            errors.append(f"Ligne {idx} : N° ou Intitulé manquant")
            continue

        montant = None
        if len(row) > 2 and row[2] not in (None, ""):
            try:
                montant = float(str(row[2]).replace(",", "."))
            except ValueError:
                errors.append(f"Ligne {idx} : montant invalide")

        duree_travaux = str(row[7]).strip() if len(row) > 7 and row[7] is not None else None
        dao = Dao(
            numero=numero,
            intitule=intitule,
            montant_usd=montant,
            date_lancement_prevue=_to_date(row[3] if len(row) > 3 else None),
            date_lancement_reelle=_to_date(row[4] if len(row) > 4 else None),
            date_remise_offres=_to_date(row[5] if len(row) > 5 else None),
            date_signature_contrat=_to_date(row[6] if len(row) > 6 else None),
            duree_travaux=duree_travaux,
            statut_contrat=_to_statut(row[8] if len(row) > 8 else None),
        )
        _sync_duree(dao)
        db.add(dao)
        db.flush()

        sites_field = row[9] if len(row) > 9 else None
        if sites_field:
            for name in re.split(r"[;,]", str(sites_field)):
                name = name.strip()
                if not name:
                    continue
                site = db.query(Site).filter(func.lower(Site.nom) == name.lower()).first()
                if not site:
                    site = Site(nom=name)
                    db.add(site)
                    db.flush()
                    sites_created += 1
                exists = (
                    db.query(DaoSite)
                    .filter(DaoSite.dao_id == dao.id, DaoSite.site_id == site.id)
                    .first()
                )
                if not exists:
                    db.add(DaoSite(dao_id=dao.id, site_id=site.id))
        created += 1

    db.commit()
    log_action(db, user, "IMPORT", "dao", None, f"{created} DAO importes")
    return {"created": created, "sites_created": sites_created, "errors": errors}


@router.get("/{dao_id}", response_model=DaoOut)
def get_dao(dao_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    dao = db.get(Dao, dao_id)
    if not dao:
        raise HTTPException(status_code=404, detail="DAO introuvable")
    return _with_counts(db, [dao])[0]


@router.put("/{dao_id}", response_model=DaoOut)
def update_dao(
    dao_id: int,
    payload: DaoUpdate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    dao = db.get(Dao, dao_id)
    if not dao:
        raise HTTPException(status_code=404, detail="DAO introuvable")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(dao, k, v)
    _sync_duree(dao)
    db.commit()
    db.refresh(dao)
    log_action(db, user, "UPDATE", "dao", dao.id, f"DAO {dao.numero}")
    return dao


@router.delete("/{dao_id}", status_code=204)
def delete_dao(
    dao_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    dao = db.get(Dao, dao_id)
    if not dao:
        raise HTTPException(status_code=404, detail="DAO introuvable")
    db.delete(dao)
    db.commit()
    log_action(db, user, "DELETE", "dao", dao_id, f"DAO {dao.numero}")


@router.get("/{dao_id}/sites", response_model=list[SiteOut])
def list_dao_sites(
    dao_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    return (
        db.query(Site)
        .join(DaoSite, DaoSite.site_id == Site.id)
        .filter(DaoSite.dao_id == dao_id)
        .order_by(Site.nom)
        .all()
    )


@router.get("/{dao_id}/lots", response_model=list[DaoLotOut])
def list_dao_lots(
    dao_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    if not db.get(Dao, dao_id):
        raise HTTPException(status_code=404, detail="DAO introuvable")
    return (
        db.query(DaoLot)
        .filter(DaoLot.dao_id == dao_id)
        .order_by(DaoLot.ordre, DaoLot.numero)
        .all()
    )


@router.post("/{dao_id}/lots", response_model=DaoLotOut, status_code=201)
def create_dao_lot(
    dao_id: int,
    payload: DaoLotCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    if not db.get(Dao, dao_id):
        raise HTTPException(status_code=404, detail="DAO introuvable")
    lot = DaoLot(dao_id=dao_id, **payload.model_dump())
    db.add(lot)
    db.commit()
    db.refresh(lot)
    log_action(db, user, "CREATE", "dao_lot", lot.id, f"DAO {dao_id} lot {lot.numero}")
    return lot


@router.put("/{dao_id}/lots/{lot_id}", response_model=DaoLotOut)
def update_dao_lot(
    dao_id: int,
    lot_id: int,
    payload: DaoLotUpdate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    lot = db.get(DaoLot, lot_id)
    if not lot or lot.dao_id != dao_id:
        raise HTTPException(status_code=404, detail="Lot introuvable")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(lot, k, v)
    if "numero" in data:
        db.query(DaoSite).filter(DaoSite.dao_lot_id == lot.id).update(
            {DaoSite.lot: lot.numero}, synchronize_session=False
        )
    db.commit()
    db.refresh(lot)
    log_action(db, user, "UPDATE", "dao_lot", lot.id, f"DAO {dao_id} lot {lot.numero}")
    return lot


@router.delete("/{dao_id}/lots/{lot_id}", status_code=204)
def delete_dao_lot(
    dao_id: int,
    lot_id: int,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    lot = db.get(DaoLot, lot_id)
    if not lot or lot.dao_id != dao_id:
        raise HTTPException(status_code=404, detail="Lot introuvable")
    db.delete(lot)
    db.commit()
    log_action(db, user, "DELETE", "dao_lot", lot_id, f"DAO {dao_id} lot {lot.numero}")


@router.get("/{dao_id}/rattachements")
def list_rattachements(
    dao_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    if not db.get(Dao, dao_id):
        raise HTTPException(status_code=404, detail="DAO introuvable")
    links = (
        db.query(DaoSite)
        .filter(DaoSite.dao_id == dao_id)
        .order_by(DaoSite.id)
        .all()
    )
    return [
        {
            "id": l.id,
            "site_id": l.site_id,
            "site_nom": l.site.nom if l.site else None,
            "site_code": l.site.code if l.site else None,
            "zone": l.site.zone if l.site else None,
            "ouvrage": l.site.ouvrage if l.site else None,
            "enjeu_foncier": l.site.enjeu_foncier if l.site else None,
            "lot_id": l.dao_lot_id,
            "lot_numero": l.dao_lot.numero if l.dao_lot else l.lot,
            "lot_libelle": l.dao_lot.libelle if l.dao_lot else None,
        }
        for l in links
    ]


@router.post("/{dao_id}/sites", status_code=201)
def link_site(
    dao_id: int,
    payload: DaoSiteLink,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    if not db.get(Dao, dao_id):
        raise HTTPException(status_code=404, detail="DAO introuvable")
    if not db.get(Site, payload.site_id):
        raise HTTPException(status_code=404, detail="Site introuvable")
    lot_obj = None
    if payload.lot_id is not None:
        lot_obj = db.get(DaoLot, payload.lot_id)
        if not lot_obj or lot_obj.dao_id != dao_id:
            raise HTTPException(status_code=404, detail="Lot introuvable")
    lot_value = lot_obj.numero if lot_obj else payload.lot
    exists = (
        db.query(DaoSite)
        .filter(
            DaoSite.dao_id == dao_id,
            DaoSite.site_id == payload.site_id,
            DaoSite.lot.is_(lot_value) if lot_value is None else DaoSite.lot == lot_value,
        )
        .first()
    )
    if exists:
        raise HTTPException(status_code=409, detail="Association deja existante")
    link = DaoSite(
        dao_id=dao_id,
        site_id=payload.site_id,
        lot=lot_value,
        dao_lot_id=lot_obj.id if lot_obj else None,
    )
    db.add(link)
    db.commit()
    log_action(db, user, "LINK", "dao_site", link.id, f"DAO {dao_id} <-> Site {payload.site_id}")
    return {"id": link.id}


@router.delete("/{dao_id}/rattachements/{link_id}", status_code=204)
def unlink_rattachement(
    dao_id: int,
    link_id: int,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    link = db.get(DaoSite, link_id)
    if not link or link.dao_id != dao_id:
        raise HTTPException(status_code=404, detail="Association introuvable")
    db.delete(link)
    db.commit()
    log_action(db, user, "UNLINK", "dao_site", link_id, f"DAO {dao_id} <-/-> Site {link.site_id}")


@router.put("/{dao_id}/rattachements/{link_id}")
def update_rattachement(
    dao_id: int,
    link_id: int,
    payload: DaoRattachementUpdate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    link = db.get(DaoSite, link_id)
    if not link or link.dao_id != dao_id:
        raise HTTPException(status_code=404, detail="Association introuvable")
    lot_obj = None
    if payload.lot_id is not None:
        lot_obj = db.get(DaoLot, payload.lot_id)
        if not lot_obj or lot_obj.dao_id != dao_id:
            raise HTTPException(status_code=404, detail="Lot introuvable")
    new_lot = lot_obj.numero if lot_obj else None
    conflict = (
        db.query(DaoSite)
        .filter(
            DaoSite.dao_id == dao_id,
            DaoSite.site_id == link.site_id,
            DaoSite.id != link.id,
            DaoSite.lot.is_(new_lot) if new_lot is None else DaoSite.lot == new_lot,
        )
        .first()
    )
    if conflict:
        raise HTTPException(status_code=409, detail="Ce lot est deja rattache a ce site")
    link.lot = new_lot
    link.dao_lot_id = lot_obj.id if lot_obj else None
    db.commit()
    db.refresh(link)
    log_action(db, user, "UPDATE", "dao_site", link.id, f"DAO {dao_id} site {link.site_id} lot {new_lot}")
    return {
        "id": link.id,
        "site_id": link.site_id,
        "lot_id": link.dao_lot_id,
        "lot_numero": link.dao_lot.numero if link.dao_lot else link.lot,
        "lot_libelle": link.dao_lot.libelle if link.dao_lot else None,
    }



@router.delete("/{dao_id}/sites/{site_id}", status_code=204)
def unlink_site(
    dao_id: int,
    site_id: int,
    lot: str | None = Query(None),
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    query = db.query(DaoSite).filter(DaoSite.dao_id == dao_id, DaoSite.site_id == site_id)
    if lot is None:
        query = query.filter(DaoSite.lot.is_(None))
    else:
        query = query.filter(DaoSite.lot == lot)
    link = query.first()
    if not link:
        raise HTTPException(status_code=404, detail="Association introuvable")
    db.delete(link)
    db.commit()
    log_action(db, user, "UNLINK", "dao_site", link.id, f"DAO {dao_id} <-/-> Site {site_id}")
