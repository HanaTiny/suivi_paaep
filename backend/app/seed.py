from .config import settings
from .database import SessionLocal
from .models import AppUser
from .security import hash_password


def ensure_admin() -> None:
    db = SessionLocal()
    try:
        exists = db.query(AppUser).filter(AppUser.username == settings.admin_username).first()
        if not exists:
            db.add(
                AppUser(
                    username=settings.admin_username,
                    password_hash=hash_password(settings.admin_password),
                    nom_complet="Administrateur",
                    role="ADMIN",
                    organisation="UGP",
                    is_active=True,
                )
            )
            db.commit()
    finally:
        db.close()
