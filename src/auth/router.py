"""Auth API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.auth.dependencies import get_current_user, require_role
from src.auth.models import (
    Role,
    Token,
    TokenData,
    TokenRefresh,
    UserCreate,
    UserResponse,
)
from src.auth.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    verify_token,
)
from src.db import User, get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse)
async def register(
    body: UserCreate,
    user: TokenData = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    """Register a new user (admin only)."""
    existing = db.query(User).filter(User.username == body.username).first()
    if existing:
        raise HTTPException(status_code=409, detail="Username already exists")
    new_user = User(
        username=body.username,
        email=f"{body.username}@placeholder.local",
        password_hash=hash_password(body.password),
        role=body.role.value,
        disabled=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return UserResponse(
        username=new_user.username, role=Role(new_user.role), disabled=new_user.disabled
    )


@router.post("/login", response_model=Token)
async def login(body: UserCreate, db: Session = Depends(get_db)):
    """Login and get JWT tokens."""
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if user.disabled:
        raise HTTPException(status_code=403, detail="Account disabled")

    token_data = {"sub": user.username, "role": user.role}
    return Token(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


@router.post("/refresh", response_model=Token)
async def refresh(body: TokenRefresh, db: Session = Depends(get_db)):
    """Refresh an access token."""
    token_data = verify_token(body.refresh_token)
    if token_data is None:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user = db.query(User).filter(User.username == token_data.sub).first()
    if not user or user.disabled:
        raise HTTPException(status_code=401, detail="User not found or disabled")

    new_token_data = {"sub": user.username, "role": user.role}
    return Token(
        access_token=create_access_token(new_token_data),
        refresh_token=create_refresh_token(new_token_data),
    )


@router.get("/me", response_model=UserResponse)
async def me(
    user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get current user info."""
    db_user = db.query(User).filter(User.username == user.sub).first()
    if not db_user:
        return UserResponse(username=user.sub, role=user.role, disabled=False)
    return UserResponse(
        username=db_user.username,
        role=Role(db_user.role),
        disabled=db_user.disabled,
    )
