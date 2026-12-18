from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_admin
from ..models import AppUser
from ..schemas import LoginRequest, Token, UserCreate, UserOut, UserUpdate
from ..security import create_access_token, hash_password, verify_password
from ..services.audit import log_action

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(AppUser).filter(AppUser.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Identifiants incorrects")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Compte desactive")
    user.last_login = datetime.now(timezone.utc)
    db.commit()
    token = create_access_token(user.username, {"role": user.role, "uid": user.id})
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut)
def me(user: AppUser = Depends(get_current_user)):
    return user


@router.get("/utilisateurs", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: AppUser = Depends(require_admin)):
    return db.query(AppUser).order_by(AppUser.username).all()


@router.post("/utilisateurs", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate, db: Session = Depends(get_db), admin: AppUser = Depends(require_admin)
):
    if db.query(AppUser).filter(AppUser.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Nom d'utilisateur deja utilise")
    user = AppUser(
        username=payload.username,
        password_hash=hash_password(payload.password),
        nom_complet=payload.nom_complet,
        email=payload.email,
        role=payload.role,
        organisation=payload.organisation,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_action(db, admin, "CREATE", "app_user", user.id, f"Creation utilisateur {user.username}")
    return user


@router.put("/utilisateurs/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    admin: AppUser = Depends(require_admin),
):
    user = db.get(AppUser, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    data = payload.model_dump(exclude_unset=True)
    password = data.pop("password", None)
    for k, v in data.items():
        setattr(user, k, v)
    if password:
        user.password_hash = hash_password(password)
    db.commit()
    db.refresh(user)
    log_action(db, admin, "UPDATE", "app_user", user.id, f"Mise a jour {user.username}")
    return user
