"""
Audit Log model for Police Assistant System.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.dependencies import Base


class AuditLogEntry(Base):
    """Audit log entry model for comprehensive audit trail."""

    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Timestamp
    timestamp = Column(DateTime, nullable=False, index=True)

    # Action information
    action = Column(String(100), nullable=False, index=True)

    # User information
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)

    # Resource information
    resource_type = Column(String(100), nullable=True, index=True)
    resource_id = Column(UUID(as_uuid=True), nullable=True, index=True)

    # Request information
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)

    # Change details
    details = Column(JSONB, nullable=True)
    before_values = Column(JSONB, nullable=True)
    after_values = Column(JSONB, nullable=True)

    # Status
    status = Column(String(50), nullable=False, default="success")  # success, failure
    error_message = Column(Text, nullable=True)

    # Integrity
    signature = Column(String(64), nullable=False)  # SHA-256 signature for integrity

    # Indexes for common queries
    __table_args__ = (
        Index('ix_audit_logs_user_timestamp', 'user_id', 'timestamp'),
        Index('ix_audit_logs_resource_timestamp', 'resource_type', 'resource_id', 'timestamp'),
        Index('ix_audit_logs_action_timestamp', 'action', 'timestamp'),
    )

    def __repr__(self) -> str:
        return f"<AuditLogEntry {self.action} at {self.timestamp}>"