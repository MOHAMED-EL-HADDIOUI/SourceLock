"""Security API endpoints — audit log queries."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.auth.dependencies import require_role
from src.auth.models import Role, TokenData
from src.db import get_db
from src.security.audit import AuditLogger

router = APIRouter(prefix="/security", tags=["security"])


@router.get("/audit/events")
async def list_audit_events(
    limit: int = Query(100, le=1000),
    user: str | None = Query(None),
    action: str | None = Query(None),
    _auth: TokenData = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    """List audit events (admin only)."""
    audit = AuditLogger(db)
    return {"events": audit.get_events(limit=limit, user=user, action=action)}
