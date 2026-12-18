from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import AppUser, Commune, District, Region

router = APIRouter(prefix="/api/carte", tags=["carte"])


def _fc(features):
    return {"type": "FeatureCollection", "features": features}


@router.get("/regions")
def regions_geojson(db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)):
    features = []
    for r in db.query(Region).filter(Region.latitude.isnot(None)).all():
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [r.longitude, r.latitude]},
                "properties": {"id": r.id, "nom": r.nom, "code": r.code},
            }
        )
    return _fc(features)


@router.get("/districts")
def districts_geojson(
    region_id: int | None = None, db: Session = Depends(get_db), _: AppUser = Depends(get_current_user)
):
    query = db.query(District).filter(District.latitude.isnot(None))
    if region_id:
        query = query.filter(District.region_id == region_id)
    features = []
    for d in query.all():
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [d.longitude, d.latitude]},
                "properties": {"id": d.id, "nom": d.nom, "region_id": d.region_id},
            }
        )
    return _fc(features)


@router.get("/communes")
def communes_geojson(
    district_id: int | None = None,
    limit: int = 5000,
    db: Session = Depends(get_db),
    _: AppUser = Depends(get_current_user),
):
    query = db.query(Commune).filter(Commune.latitude.isnot(None))
    if district_id:
        query = query.filter(Commune.district_id == district_id)
    features = []
    for c in query.limit(limit).all():
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [c.longitude, c.latitude]},
                "properties": {"id": c.id, "nom": c.nom, "district_id": c.district_id},
            }
        )
    return _fc(features)
