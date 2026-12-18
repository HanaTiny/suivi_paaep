from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

ALERT_SQL = """
SELECT etape_id, site_id, site, etape, statut, date_prevue, date_realisation, type_alerte
FROM suivi.v_alerte
WHERE type_alerte IS NOT NULL
"""


def get_alertes(db: Session, site_id: Optional[int] = None) -> list[dict]:
    sql = ALERT_SQL
    params: dict = {}
    if site_id is not None:
        sql += " AND site_id = :site_id"
        params["site_id"] = site_id
    sql += """
    ORDER BY CASE type_alerte
                 WHEN 'RETARD' THEN 1
                 WHEN 'ECHEANCE_PROCHE' THEN 2
                 ELSE 3
             END,
             date_prevue NULLS LAST
    """
    rows = db.execute(text(sql), params).mappings().all()
    return [dict(r) for r in rows]


def count_alertes(db: Session, site_id: Optional[int] = None) -> int:
    return len(get_alertes(db, site_id=site_id))


def alertes_par_site(db: Session) -> dict[int, int]:
    sql = """
    SELECT site_id, count(*) AS n
    FROM suivi.v_alerte
    WHERE type_alerte IS NOT NULL
    GROUP BY site_id
    """
    rows = db.execute(text(sql)).all()
    return {r.site_id: r.n for r in rows}
