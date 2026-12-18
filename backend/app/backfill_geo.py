"""Relie les sites a la geographie (region/district/commune) par heuristique
sur le nom du site et la ville. A lancer :

    python -m app.backfill_geo
"""
from __future__ import annotations

import unicodedata

from .database import SessionLocal
from .models import Commune, District, Region, Site


def norm(v) -> str:
    if v is None:
        return ""
    t = str(v).strip().lower()
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(t.split())


def main() -> None:
    db = SessionLocal()
    try:
        regions = db.query(Region).all()
        districts = db.query(District).all()
        communes = db.query(Commune).all()

        dist_by_id = {d.id: d for d in districts}
        region_by_id = {r.id: r for r in regions}

        # candidats (nom normalise -> (region_id, district_id, commune_id))
        candidates = []
        for d in districts:
            n = norm(d.nom)
            if len(n) >= 4:
                candidates.append((n, d.region_id, d.id, None))
        for c in communes:
            n = norm(c.nom)
            if len(n) >= 4:
                d = dist_by_id.get(c.district_id)
                candidates.append((n, d.region_id if d else None, c.district_id, c.id))
        candidates.sort(key=lambda x: -len(x[0]))

        # fallback : premier mot du nom de district
        token_map = {}
        for d in districts:
            parts = norm(d.nom).split()
            if parts and len(parts[0]) >= 5:
                token_map.setdefault(parts[0], []).append(d)

        sites = db.query(Site).filter(Site.region_id.is_(None)).all()
        linked = 0
        for s in sites:
            text = norm(f"{s.nom or ''} {s.ville_district or ''}")
            if not text:
                continue
            match = next((c for c in candidates if c[0] in text), None)
            if match:
                s.region_id, s.district_id, s.commune_id = match[1], match[2], match[3]
                linked += 1
                continue
            # fallback premier mot
            best = None
            for tok, ds in token_map.items():
                if tok in text and (best is None or len(tok) > len(best[0])):
                    best = (tok, ds)
            if best:
                ds = best[1]
                region_ids = {d.region_id for d in ds if d.region_id}
                s.region_id = next(iter(region_ids)) if len(region_ids) == 1 else ds[0].region_id
                s.district_id = ds[0].id if len(ds) == 1 else None
                linked += 1

        db.commit()
        rest = db.query(Site).filter(Site.region_id.is_(None)).count()
        print(f"Sites relies: {linked} | restant non localises: {rest}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
