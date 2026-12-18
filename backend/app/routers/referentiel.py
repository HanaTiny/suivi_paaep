from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    CircuitEtape,
    Commune,
    District,
    Parametre,
    ProcedureType,
    RefStatutJuridique,
    Region,
    Vigilance,
)
from ..schemas import (
    CircuitEtapeOut,
    CommuneOut,
    DistrictOut,
    ParametreOut,
    ProcedureTypeOut,
    RefStatutJuridiqueOut,
    RegionOut,
    VigilanceOut,
)

router = APIRouter(prefix="/api", tags=["referentiel"])


@router.get("/regions", response_model=list[RegionOut])
def list_regions(db: Session = Depends(get_db)):
    return db.query(Region).order_by(Region.nom).all()


@router.get("/districts", response_model=list[DistrictOut])
def list_districts(region_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(District)
    if region_id:
        q = q.filter(District.region_id == region_id)
    return q.order_by(District.nom).all()


@router.get("/communes", response_model=list[CommuneOut])
def list_communes(
    district_id: int | None = None,
    q: str | None = Query(None, description="Recherche par nom"),
    limit: int = Query(50, le=2000),
    db: Session = Depends(get_db),
):
    query = db.query(Commune)
    if district_id:
        query = query.filter(Commune.district_id == district_id)
    if q:
        query = query.filter(Commune.nom.ilike(f"%{q}%"))
    return query.order_by(Commune.nom).limit(limit).all()


@router.get("/procedures", response_model=list[ProcedureTypeOut])
def list_procedures(db: Session = Depends(get_db)):
    return db.query(ProcedureType).order_by(ProcedureType.libelle).all()


@router.get("/parametres", response_model=list[ParametreOut])
def list_parametres(db: Session = Depends(get_db)):
    return db.query(Parametre).order_by(Parametre.cle).all()


@router.get("/ref/statuts-juridiques", response_model=list[RefStatutJuridiqueOut])
def list_statuts_juridiques(db: Session = Depends(get_db)):
    return db.query(RefStatutJuridique).order_by(RefStatutJuridique.ordre).all()


@router.get("/ref/circuits")
def list_circuits(source: str | None = None, db: Session = Depends(get_db)):
    query = db.query(CircuitEtape.circuit).distinct()
    if source:
        query = query.filter(CircuitEtape.source == source)
    return [r[0] for r in query.order_by(CircuitEtape.circuit).all()]


@router.get("/ref/circuits/{circuit}/etapes", response_model=list[CircuitEtapeOut])
def list_circuit_etapes(
    circuit: str, source: str | None = None, db: Session = Depends(get_db)
):
    query = db.query(CircuitEtape).filter(CircuitEtape.circuit == circuit)
    if source:
        query = query.filter(CircuitEtape.source == source)
    return query.order_by(CircuitEtape.source, CircuitEtape.rang).all()


@router.get("/ref/circuit-etapes", response_model=list[CircuitEtapeOut])
def list_all_circuit_etapes(
    source: str | None = None, circuit: str | None = None, db: Session = Depends(get_db)
):
    query = db.query(CircuitEtape)
    if source:
        query = query.filter(CircuitEtape.source == source)
    if circuit:
        query = query.filter(CircuitEtape.circuit == circuit)
    return query.order_by(CircuitEtape.circuit, CircuitEtape.source, CircuitEtape.rang).all()


@router.get("/vigilance", response_model=list[VigilanceOut])
def list_vigilance(db: Session = Depends(get_db)):
    return db.query(Vigilance).order_by(Vigilance.ordre).all()
