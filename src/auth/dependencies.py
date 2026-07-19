"""FastAPI dependencies for auth."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.auth.models import Role, TokenData
from src.auth.security import verify_api_key, verify_token
from src.config import settings

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> TokenData:
    """Extract and validate the current user from JWT or API key."""
    if not settings.auth_enabled:
        return TokenData(sub="anonymous", role=Role.ADMIN)

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    # Try JWT first
    token_data = verify_token(token)
    if token_data is not None:
        return token_data

    # Try API key
    token_data = verify_api_key(token)
    if token_data is not None:
        return token_data

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_role(*allowed_roles: Role):
    """Dependency factory that requires the user to have one of the given roles."""

    async def _check(user: TokenData = Depends(get_current_user)) -> TokenData:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role.value}' not in {[r.value for r in allowed_roles]}",
            )
        return user

    return _check
