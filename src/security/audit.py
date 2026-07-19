"""Enterprise audit logging — immutable event trail."""

import json
import logging
import uuid
from datetime import UTC, datetime
from enum import Enum

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import Session

from src.db.models import Base

logger = logging.getLogger(__name__)


class AuditAction(str, Enum):
    """Audit event types."""

    # Authentication
    USER_LOGIN = "USER_LOGIN"
    USER_LOGOUT = "USER_LOGOUT"
    TOKEN_REFRESH = "TOKEN_REFRESH"
    FAILED_LOGIN = "FAILED_LOGIN"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"

    # Documents
    DOCUMENT_UPLOAD = "DOCUMENT_UPLOAD"
    DOCUMENT_DELETE = "DOCUMENT_DELETE"
    DOCUMENT_SEARCH = "DOCUMENT_SEARCH"

    # Administration
    ROLE_CHANGED = "ROLE_CHANGED"
    USER_CREATED = "USER_CREATED"
    USER_DISABLED = "USER_DISABLED"
    API_KEY_CREATED = "API_KEY_CREATED"


class AuditEvent(Base):
    """Immutable audit event record."""

    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    user = Column(String(128), nullable=False, index=True)
    action = Column(String(64), nullable=False, index=True)
    ip_address = Column(String(45), nullable=True)
    request_id = Column(String(36), nullable=True, index=True)
    metadata_json = Column(Text, nullable=True)
    tenant_id = Column(String(64), nullable=True, index=True)


class AuditLogger:
    """Structured audit logger that writes to the database."""

    def __init__(self, db: Session):
        self.db = db

    def log(
        self,
        action: AuditAction,
        user: str,
        ip_address: str | None = None,
        request_id: str | None = None,
        metadata: dict | None = None,
        tenant_id: str | None = None,
    ):
        """Record an audit event."""
        event = AuditEvent(
            timestamp=datetime.now(UTC),
            user=user,
            action=action.value,
            ip_address=ip_address,
            request_id=request_id or str(uuid.uuid4())[:8],
            metadata_json=json.dumps(metadata) if metadata else None,
            tenant_id=tenant_id,
        )
        self.db.add(event)
        self.db.commit()

        # Also log to structured logger for real-time monitoring
        logger.info(
            "AUDIT %s user=%s ip=%s request=%s",
            action.value,
            user,
            ip_address or "unknown",
            request_id or "none",
        )

    def log_login(self, user: str, ip: str | None = None, request_id: str | None = None):
        self.log(AuditAction.USER_LOGIN, user, ip, request_id)

    def log_failed_login(self, user: str, ip: str | None = None, request_id: str | None = None):
        self.log(AuditAction.FAILED_LOGIN, user, ip, request_id)

    def log_search(
        self, user: str, query: str, ip: str | None = None, request_id: str | None = None
    ):
        self.log(AuditAction.DOCUMENT_SEARCH, user, ip, request_id, {"query": query[:200]})

    def log_upload(
        self, user: str, filename: str, ip: str | None = None, request_id: str | None = None
    ):
        self.log(AuditAction.DOCUMENT_UPLOAD, user, ip, request_id, {"filename": filename})

    def log_delete(
        self, user: str, doc_id: str, ip: str | None = None, request_id: str | None = None
    ):
        self.log(AuditAction.DOCUMENT_DELETE, user, ip, request_id, {"doc_id": doc_id})

    def get_events(
        self,
        limit: int = 100,
        user: str | None = None,
        action: str | None = None,
    ) -> list[dict]:
        """Query audit events (admin only)."""
        query = self.db.query(AuditEvent)
        if user:
            query = query.filter(AuditEvent.user == user)
        if action:
            query = query.filter(AuditEvent.action == action)
        events = query.order_by(AuditEvent.timestamp.desc()).limit(limit).all()
        return [
            {
                "id": e.id,
                "timestamp": e.timestamp.isoformat(),
                "user": e.user,
                "action": e.action,
                "ip_address": e.ip_address,
                "request_id": e.request_id,
                "metadata": json.loads(e.metadata_json) if e.metadata_json else None,
            }
            for e in events
        ]
