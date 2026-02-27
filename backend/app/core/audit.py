"""
Audit logging service for tracking all system actions.
Provides comprehensive audit trail with cryptographic integrity.
"""

import json
import hashlib
from datetime import datetime
from typing import Optional, Any, Dict
from enum import Enum
import os

import structlog


logger = structlog.get_logger()


class AuditAction(str, Enum):
    """Types of auditable actions."""

    # Authentication
    LOGIN = "login"
    LOGOUT = "logout"
    MFA_VERIFY = "mfa_verify"
    TOKEN_REFRESH = "token_refresh"

    # CRUD operations
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"

    # Document operations
    DOCUMENT_UPLOAD = "document_upload"
    DOCUMENT_PROCESS = "document_process"
    DOCUMENT_DOWNLOAD = "document_download"

    # Query operations
    QUERY_EXECUTE = "query_execute"
    QUERY_VOICE = "query_voice"

    # AI/ML operations
    LLM_REQUEST = "llm_request"
    RAG_QUERY = "rag_query"
    EMBEDDING_GENERATE = "embedding_generate"
    SUMMARIZATION = "summarization"

    # Zone operations
    ZONE_ASSIGN = "zone_assign"
    ZONE_VERIFY = "zone_verify"

    # Update workflow
    UPDATE_PROPOSE = "update_propose"
    UPDATE_CONFIRM = "update_confirm"
    UPDATE_REJECT = "update_reject"

    # Admin operations
    USER_CREATE = "user_create"
    USER_UPDATE = "user_update"
    USER_DISABLE = "user_disable"
    SETTINGS_CHANGE = "settings_change"

    # Security events
    ACCESS_DENIED = "access_denied"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    ENCRYPTION_KEY_ROTATE = "encryption_key_rotate"


class AuditLog:
    """Audit log entry structure."""

    def __init__(
        self,
        action: AuditAction,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        before_values: Optional[Dict[str, Any]] = None,
        after_values: Optional[Dict[str, Any]] = None,
        status: str = "success",
        error_message: Optional[str] = None,
    ):
        self.timestamp = datetime.utcnow()
        self.action = action
        self.user_id = user_id
        self.resource_type = resource_type
        self.resource_id = resource_id
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.details = details or {}
        self.before_values = before_values
        self.after_values = after_values
        self.status = status
        self.error_message = error_message
        self.signature = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert audit log to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value,
            "user_id": self.user_id,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "details": self.details,
            "before_values": self.before_values,
            "after_values": self.after_values,
            "status": self.status,
            "error_message": self.error_message,
            "signature": self.signature,
        }

    def compute_signature(self, secret_key: str) -> str:
        """Compute cryptographic signature for integrity verification."""
        data = {
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value,
            "user_id": self.user_id,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "status": self.status,
        }
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(f"{data_str}{secret_key}".encode()).hexdigest()

    def sign(self, secret_key: str) -> None:
        """Sign the audit log entry."""
        self.signature = self.compute_signature(secret_key)

    def verify_signature(self, secret_key: str) -> bool:
        """Verify the audit log signature."""
        if not self.signature:
            return False
        expected = self.compute_signature(secret_key)
        return self.signature == expected


# Global audit logger instance
_audit_logger: Optional[structlog.stdlib.BoundLogger] = None
_audit_file_handler = None


def init_audit_logger() -> None:
    """Initialize the audit logger."""
    global _audit_logger, _audit_file_handler

    # Ensure log directory exists
    log_dir = os.path.dirname(settings.AUDIT_LOG_PATH)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Configure structlog for audit logging
    _audit_logger = structlog.get_logger("audit")

    logger.info("Audit logger initialized", path=settings.AUDIT_LOG_PATH)


from app.config import settings


async def log_audit(
    action: AuditAction,
    user_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    before_values: Optional[Dict[str, Any]] = None,
    after_values: Optional[Dict[str, Any]] = None,
    status: str = "success",
    error_message: Optional[str] = None,
) -> AuditLog:
    """
    Log an audit event.
    This is the main function for recording audit entries.
    """
    # Create audit log entry
    audit_log = AuditLog(
        action=action,
        user_id=user_id,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details=details,
        before_values=before_values,
        after_values=after_values,
        status=status,
        error_message=error_message,
    )

    # Sign the entry
    audit_log.sign(settings.SECRET_KEY)

    # Log to structured logger
    if _audit_logger:
        _audit_logger.info(
            "audit_event",
            **audit_log.to_dict(),
        )

    # Also log to database for querying
    await _save_audit_to_db(audit_log)

    return audit_log


async def _save_audit_to_db(audit_log: AuditLog) -> None:
    """Save audit log to database for querying."""
    from app.dependencies import AsyncSessionLocal
    from app.models.audit_log import AuditLogEntry
    from sqlalchemy import select

    try:
        async with AsyncSessionLocal() as session:
            entry = AuditLogEntry(
                timestamp=audit_log.timestamp,
                action=audit_log.action.value,
                user_id=audit_log.user_id,
                resource_type=audit_log.resource_type,
                resource_id=audit_log.resource_id,
                ip_address=audit_log.ip_address,
                user_agent=audit_log.user_agent,
                details=audit_log.details,
                before_values=audit_log.before_values,
                after_values=audit_log.after_values,
                status=audit_log.status,
                error_message=audit_log.error_message,
                signature=audit_log.signature,
            )
            session.add(entry)
            await session.commit()
    except Exception as e:
        logger.error(f"Failed to save audit log to database: {e}")


async def get_audit_logs(
    user_id: Optional[str] = None,
    action: Optional[AuditAction] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[AuditLog]:
    """
    Query audit logs with filters.
    """
    from app.dependencies import AsyncSessionLocal
    from app.models.audit_log import AuditLogEntry
    from sqlalchemy import select

    async with AsyncSessionLocal() as session:
        query = select(AuditLogEntry)

        if user_id:
            query = query.where(AuditLogEntry.user_id == user_id)
        if action:
            query = query.where(AuditLogEntry.action == action.value)
        if resource_type:
            query = query.where(AuditLogEntry.resource_type == resource_type)
        if resource_id:
            query = query.where(AuditLogEntry.resource_id == resource_id)
        if start_date:
            query = query.where(AuditLogEntry.timestamp >= start_date)
        if end_date:
            query = query.where(AuditLogEntry.timestamp <= end_date)

        query = query.order_by(AuditLogEntry.timestamp.desc())
        query = query.limit(limit).offset(offset)

        result = await session.execute(query)
        entries = result.scalars().all()

        return [
            AuditLog(
                action=AuditAction(entry.action),
                user_id=entry.user_id,
                resource_type=entry.resource_type,
                resource_id=entry.resource_id,
                ip_address=entry.ip_address,
                user_agent=entry.user_agent,
                details=entry.details,
                before_values=entry.before_values,
                after_values=entry.after_values,
                status=entry.status,
                error_message=entry.error_message,
            )
            for entry in entries
        ]


def verify_audit_integrity(audit_log: AuditLog) -> bool:
    """Verify the integrity of an audit log entry."""
    return audit_log.verify_signature(settings.SECRET_KEY)