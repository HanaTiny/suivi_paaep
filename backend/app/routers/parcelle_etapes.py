from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_editor
from ..models import (
    AppUser,
    CircuitEtape,
    CircuitSousEtape,
    CircuitTransition,
    ParcelleEtape,
    ParcellePap,
    RefStatutJuridique,
)
from ..schemas import ParcelleEtapeCreate, ParcelleEtapeOut, ParcelleEtapeUpdate
from ..services.audit import log_action

router = APIRouter(prefix="/api", tags=["parcelle-etapes"])

STATUTS = {"a_initier", "en_cours", "bloque", "termine", "a_verifier", "abandonne"}


def _enrich(etape: ParcelleEtape) -> ParcelleEtape:
    children = etape.sous_actions or []
    etape.nb_sous_actions = len(children)
    etape.nb_terminees = sum(1 for c in children if c.statut == "termine")
    return etape


def _get_parcelle(db: Session, parcelle_id: int) -> ParcellePap:
    p = db.get(ParcellePap, parcelle_id)
    if not p:
        raise HTTPException(status_code=404, detail="Parcelle introuvable")
    return p


def recompute_parcelle(db: Session, parcelle: ParcellePap) -> None:
    """Met a jour l'etape en cours et le % d'avancement de la parcelle
    a partir de ses etapes (hors sous-actions)."""
    etapes = (
        db.query(ParcelleEtape)
        .filter(ParcelleEtape.parcelle_id == parcelle.id, ParcelleEtape.parent_id.is_(None))
        .order_by(ParcelleEtape.ordre, ParcelleEtape.id)
        .all()
    )
    total = len(etapes)
    if total == 0:
        return
    termines = sum(1 for e in etapes if e.statut == "termine")
    parcelle.pct_avancement = round(100.0 * termines / total, 2)
    parcelle.rang_acquis = termines
    courant = next(
        (e for e in etapes if e.statut not in ("termine", "abandonne")),
        etapes[-1],
    )
    parcelle.etape_actuelle = (
        (courant.code + " " if courant.code else "") + courant.libelle
    )[:255]


def _create_etapes_from_circuit(
    db: Session,
    parcelle: ParcellePap,
    circuit: str,
    ordre_offset: int = 0,
    skip_codes: set[str] | None = None,
) -> int:
    """Cree les etapes (et sous-etapes) d'un circuit pour une parcelle."""
    skip_codes = skip_codes or set()
    modeles = (
        db.query(CircuitEtape)
        .filter(CircuitEtape.circuit == circuit)
        .order_by(CircuitEtape.rang)
        .all()
    )
    n = 0
    created: dict[str, ParcelleEtape] = {}
    for m in modeles:
        if m.code in skip_codes:
            continue
        etape = ParcelleEtape(
            parcelle_id=parcelle.id,
            circuit=circuit,
            rang=m.rang,
            code=m.code,
            libelle=m.libelle,
            statut="a_initier",
            responsable=m.responsable,
            reference_source=m.reference,
            ordre=ordre_offset + (m.rang or 0),
        )
        db.add(etape)
        created[m.code] = etape
        n += 1
    db.flush()

    sous_etapes = (
        db.query(CircuitSousEtape)
        .filter(CircuitSousEtape.circuit == circuit)
        .order_by(CircuitSousEtape.parent_code, CircuitSousEtape.rang)
        .all()
    )
    for s in sous_etapes:
        parent = created.get(s.parent_code)
        if not parent:
            continue
        db.add(
            ParcelleEtape(
                parcelle_id=parcelle.id,
                parent_id=parent.id,
                circuit=circuit,
                rang=s.rang,
                code=s.code,
                libelle=s.libelle,
                statut="a_initier",
                ordre=ordre_offset + (s.rang or 0),
            )
        )
    db.flush()
    return n


def generate_etapes(db: Session, parcelle: ParcellePap, force: bool = False) -> int:
    """Cree les etapes de la parcelle depuis le circuit du statut juridique."""
    if not parcelle.id or not parcelle.circuit:
        return 0
    existing = (
        db.query(ParcelleEtape)
        .filter(
            ParcelleEtape.parcelle_id == parcelle.id,
            ParcelleEtape.circuit == parcelle.circuit,
        )
        .count()
    )
    if existing and not force:
        return 0
    if existing and force:
        db.query(ParcelleEtape).filter(
            ParcelleEtape.parcelle_id == parcelle.id,
            ParcelleEtape.circuit == parcelle.circuit,
        ).delete()
    n = _create_etapes_from_circuit(db, parcelle, parcelle.circuit)
    recompute_parcelle(db, parcelle)
    return n


def append_circuit_etapes(db: Session, parcelle: ParcellePap, circuit: str) -> int:
    """Ajoute au dossier les etapes d'un nouveau circuit (ex. DPE apres EXP)."""
    existing_codes = {
        row[0]
        for row in db.query(ParcelleEtape.code)
        .filter(ParcelleEtape.parcelle_id == parcelle.id)
        .all()
        if row[0]
    }
    max_ordre = (
        db.query(func.max(ParcelleEtape.ordre))
        .filter(ParcelleEtape.parcelle_id == parcelle.id)
        .scalar()
        or 0
    )
    return _create_etapes_from_circuit(
        db,
        parcelle,
        circuit,
        ordre_offset=max_ordre,
        skip_codes=existing_codes,
    )


@router.get("/parcelles/{parcelle_id}/etapes", response_model=list[ParcelleEtapeOut])
def list_etapes(
    parcelle_id: int, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    p = _get_parcelle(db, parcelle_id)
    count = (
        db.query(ParcelleEtape)
        .filter(
            ParcelleEtape.parcelle_id == parcelle_id,
            ParcelleEtape.circuit == p.circuit,
        )
        .count()
    )
    if count == 0 and p.circuit:
        generate_etapes(db, p)
        db.commit()
    etapes = (
        db.query(ParcelleEtape)
        .filter(ParcelleEtape.parcelle_id == parcelle_id, ParcelleEtape.parent_id.is_(None))
        .order_by(ParcelleEtape.ordre, ParcelleEtape.id)
        .all()
    )
    if p.circuit:
        configs = {
            c.code: c
            for c in db.query(CircuitSousEtape)
            .filter(CircuitSousEtape.circuit == p.circuit)
            .all()
        }
        for e in etapes:
            for c in e.sous_actions or []:
                cfg = configs.get(c.code)
                if cfg:
                    c.champ1_label = cfg.champ1_label
                    c.champ1_type = cfg.champ1_type
                    c.champ2_label = cfg.champ2_label
                    c.champ2_type = cfg.champ2_type
    return [_enrich(e) for e in etapes]


@router.post("/parcelles/{parcelle_id}/etapes/generer", response_model=list[ParcelleEtapeOut])
def regenerer_etapes(
    parcelle_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    p = _get_parcelle(db, parcelle_id)
    if not p.circuit:
        raise HTTPException(status_code=400, detail="Aucun circuit (statut juridique non qualifie)")
    n = generate_etapes(db, p, force=True)
    db.commit()
    log_action(db, user, "GENERATE", "parcelle_etape", parcelle_id, f"{n} etapes generees")
    return list_etapes(parcelle_id, db, user)


@router.post("/parcelles/{parcelle_id}/etapes/passer-dpe", response_model=list[ParcelleEtapeOut])
def passer_dpe(
    parcelle_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    """Cloture la phase d'expropriation et ouvre le dossier DPE (circuit AFF)."""
    p = _get_parcelle(db, parcelle_id)
    transition = (
        db.query(CircuitTransition)
        .filter(CircuitTransition.circuit_from == p.circuit)
        .first()
    )
    if not transition:
        raise HTTPException(
            status_code=400,
            detail="Aucune transition de circuit n'est definie pour ce dossier",
        )
    after = (
        db.query(ParcelleEtape)
        .filter(
            ParcelleEtape.parcelle_id == parcelle_id,
            ParcelleEtape.code == transition.after_code,
            ParcelleEtape.parent_id.is_(None),
        )
        .first()
    )
    if not after:
        raise HTTPException(
            status_code=400,
            detail=f"Etape {transition.after_code} introuvable sur cette parcelle",
        )
    if after.statut != "termine":
        raise HTTPException(
            status_code=400,
            detail=f"L'etape {after.code} « {after.libelle} » doit etre terminee avant le passage au dossier DPE",
        )
    n = append_circuit_etapes(db, p, transition.circuit_to)
    if n == 0:
        raise HTTPException(
            status_code=400, detail="Le dossier DPE est deja ouvert pour cette parcelle"
        )
    ref = (
        db.query(RefStatutJuridique)
        .filter(RefStatutJuridique.circuit == transition.circuit_to)
        .first()
    )
    if ref:
        p.statut_juridique = ref.statut
    p.circuit = transition.circuit_to
    recompute_parcelle(db, p)
    db.commit()
    log_action(
        db,
        user,
        "TRANSITION",
        "parcelle_pap",
        parcelle_id,
        f"{transition.circuit_from} -> {transition.circuit_to}",
    )
    return list_etapes(parcelle_id, db, user)


@router.post("/parcelles/{parcelle_id}/etapes", response_model=ParcelleEtapeOut, status_code=201)
def create_etape(
    parcelle_id: int,
    payload: ParcelleEtapeCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    p = _get_parcelle(db, parcelle_id)
    if payload.parent_id is not None:
        parent = db.get(ParcelleEtape, payload.parent_id)
        if not parent or parent.parcelle_id != parcelle_id:
            raise HTTPException(status_code=404, detail="Etape parente introuvable")
        if parent.parent_id is not None:
            raise HTTPException(status_code=400, detail="Seuls deux niveaux sont autorises")
    data = payload.model_dump()
    if not data.get("circuit"):
        data["circuit"] = p.circuit
    etape = ParcelleEtape(**data, parcelle_id=parcelle_id)
    db.add(etape)
    db.flush()
    recompute_parcelle(db, _get_parcelle(db, parcelle_id))
    db.commit()
    db.refresh(etape)
    log_action(db, user, "CREATE", "parcelle_etape", etape.id, etape.libelle)
    return _enrich(etape)


@router.put("/parcelle-etapes/{etape_id}", response_model=ParcelleEtapeOut)
def update_etape(
    etape_id: int,
    payload: ParcelleEtapeUpdate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(require_editor),
):
    etape = db.get(ParcelleEtape, etape_id)
    if not etape:
        raise HTTPException(status_code=404, detail="Etape introuvable")
    data = payload.model_dump(exclude_unset=True)
    if data.get("statut") and data["statut"] not in STATUTS:
        raise HTTPException(status_code=400, detail="Statut invalide")
    for k, v in data.items():
        setattr(etape, k, v)
    parcelle = etape.parcelle
    db.flush()
    if parcelle:
        recompute_parcelle(db, parcelle)
    db.commit()
    db.refresh(etape)
    log_action(db, user, "UPDATE", "parcelle_etape", etape.id, etape.libelle)
    return _enrich(etape)


@router.delete("/parcelle-etapes/{etape_id}", status_code=204)
def delete_etape(
    etape_id: int, db: Session = Depends(get_db), user: AppUser = Depends(require_editor)
):
    etape = db.get(ParcelleEtape, etape_id)
    if not etape:
        raise HTTPException(status_code=404, detail="Etape introuvable")
    parcelle_id = etape.parcelle_id
    db.delete(etape)
    db.flush()
    parcelle = db.get(ParcellePap, parcelle_id)
    if parcelle:
        recompute_parcelle(db, parcelle)
    db.commit()
    log_action(db, user, "DELETE", "parcelle_etape", etape_id)
