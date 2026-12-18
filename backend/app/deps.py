from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import AppUser
from .security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

ROLE_LECTEUR = "LECTEUR"
ROLE_EDITOR = {"ADMIN", "UGP", "MEAH", "JIRAMA", "TASK_FORCE"}
ROLE_ADMIN = {"ADMIN"}


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> AppUser:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Session invalide ou expiree",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        username = payload.get("sub")
        if not username:
            raise credentials_exception
    except Exception:
        raise credentials_exception

    user = db.query(AppUser).filter(AppUser.username == username).first()
    if not user or not user.is_active:
        raise credentials_exception
    return user


def require_editor(user: AppUser = Depends(get_current_user)) -> AppUser:
    if user.role not in ROLE_EDITOR:
        raise HTTPException(status_code=403, detail="Droits insuffisants pour modifier les donnees")
    return user


def require_admin(user: AppUser = Depends(get_current_user)) -> AppUser:
    if user.role not in ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="Reserve a l'administrateur")
    return user
