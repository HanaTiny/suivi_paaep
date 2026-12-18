from typing import Optional

from sqlalchemy.orm import Session

from ..models import AppUser, AuditLog


def log_action(
    db: Session,
    user: Optional[AppUser],
    action: str,
    entite: str,
    entite_id: Optional[int] = None,
    details: Optional[str] = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            username=user.username if user else "system",
            action=action,
            entite=entite,
            entite_id=entite_id,
            details=details,
        )
    )
    db.commit()
