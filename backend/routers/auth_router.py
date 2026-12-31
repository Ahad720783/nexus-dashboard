from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from ..database import get_db
from ..models import User
from ..schemas import AuthResponse, UserLogin, UserRegister

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "sessionType": "institutional",
        "isGuest": False,
    }


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=payload.role or "Institutional Reviewer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "email": user.email, "is_guest": False})
    return {"user": _user_dict(user), "token": token}


@router.post("/login", response_model=AuthResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    token = create_access_token({"sub": str(user.id), "email": user.email, "is_guest": False})
    return {"user": _user_dict(user), "token": token}


@router.post("/guest", response_model=AuthResponse)
def guest_login():
    token = create_access_token({"sub": "guest", "is_guest": True})
    return {
        "user": {
            "id": None,
            "name": "Guest Reviewer",
            "email": None,
            "role": "Guest Reviewer",
            "sessionType": "guest",
            "isGuest": True,
        },
        "token": token,
    }


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {"user": _user_dict(current_user)}
