"""Auth models and enums."""

from enum import Enum

from pydantic import BaseModel


class Role(str, Enum):
    """User roles for RBAC."""

    ADMIN = "admin"
    EDITOR = "editor"
    READER = "reader"


class User(BaseModel):
    """User model."""

    username: str
    role: Role = Role.READER
    disabled: bool = False


class TokenData(BaseModel):
    """JWT token payload."""

    sub: str
    role: Role
    exp: int | None = None


class Token(BaseModel):
    """Token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    """Refresh token request."""

    refresh_token: str


class UserCreate(BaseModel):
    """User creation request."""

    username: str
    password: str
    role: Role = Role.READER


class UserResponse(BaseModel):
    """User response (no password)."""

    username: str
    role: Role
    disabled: bool
