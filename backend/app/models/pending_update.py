"""
Pending Update model for Police Assistant System.
Implements auto-update workflow with confirmation.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.dependencies import Base


class UpdateStatus:
    """Update status constants."""
    PENDING = "pending"
    PROCESSING = "processing"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    APPLIED = "applied"
    FAILED = "failed"


class UpdateSource:
    """Update source constants."""
    VOICE = "voice"
    TEXT = "text"
    FILE = "file"
    EMAIL = "email"
    SMS = "sms"
    API = "api"


class UpdateType:
    """Update type constants."""
    CASE_CREATE = "case_create"
    CASE_UPDATE = "case_update"
    CASE_STATUS = "case_status"
    DOCUMENT_ADD = "document_add"
    EVIDENCE_ADD = "evidence_add"
    SUSPECT_UPDATE = "suspect_update"
    WITNESS_ADD = "witness_add"
    NOTE_ADD = "note_add"


class PendingUpdate(Base):
    """Pending update model for auto-update workflow."""

    __tablename__ = "pending_updates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Associations
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=True, index=True)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"), nullable=True, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)

    # Source information
    source_type = Column(String(50), nullable=False)  # voice, text, file
    source_device = Column(String(100), nullable=True)  # web, mobile, voice_recorder

    # Raw input
    raw_content = Column(Text, nullable=True)  # Original voice transcription or text
    raw_file_path = Column(String(500), nullable=True)  # Path to original file if applicable
    raw_file_type = Column(String(50), nullable=True)

    # AI analysis results
    analyzed_content = Column(JSONB, nullable=True)  # Parsed and analyzed data
    analysis_confidence = Column(Float, nullable=True)  # AI confidence score
    analysis_metadata = Column(JSONB, nullable=True)  # Additional analysis metadata

    # Update type
    update_type = Column(String(50), nullable=True)  # case_update, case_create, etc.

    # Proposed changes
    proposed_changes = Column(JSONB, nullable=True)  # Suggested database changes
    change_summary = Column(Text, nullable=True)  # Human-readable summary

    # Impact analysis
    affected_records = Column(JSONB, nullable=True)  # List of records that will be affected
    risk_level = Column(String(20), default="low")  # low, medium, high

    # Status
    status = Column(String(50), nullable=False, default=UpdateStatus.PENDING, index=True)
    status_message = Column(Text, nullable=True)

    # Processing timestamps
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    processed_at = Column(DateTime, nullable=True)
    confirmed_at = Column(DateTime, nullable=True)

    # Confirmation details
    confirmed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    confirmation_method = Column(String(50), nullable=True)  # voice, text, button
    confirmation_notes = Column(Text, nullable=True)

    # Rejection details
    rejected_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    # Application details
    applied_at = Column(DateTime, nullable=True)
    applied_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    application_result = Column(JSONB, nullable=True)  # Result of applying the update

    # Retry information
    retry_count = Column(Integer, default=0)
    last_retry_at = Column(DateTime, nullable=True)
    error_details = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    zone = relationship("Zone", backref="pending_updates")
    case = relationship("Case", backref="pending_updates")
    user = relationship("User", foreign_keys=[user_id])
    confirmer = relationship("User", foreign_keys=[confirmed_by])
    rejecter = relationship("User", foreign_keys=[rejected_by])

    def __repr__(self) -> str:
        return f"<PendingUpdate {self.id} status={self.status}>"

    def can_confirm(self) -> bool:
        """Check if update can be confirmed."""
        return self.status == UpdateStatus.AWAITING_CONFIRMATION

    def can_reject(self) -> bool:
        """Check if update can be rejected."""
        return self.status in [UpdateStatus.PENDING, UpdateStatus.AWAITING_CONFIRMATION]


from sqlalchemy import Integer, Float


class UpdateTemplate(Base):
    """Template for common update patterns."""

    __tablename__ = "update_templates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Template identification
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    template_type = Column(String(50), nullable=False)  # case_update, suspect_add, etc.

    # Template content
    pattern = Column(Text, nullable=False)  # Regex or pattern to match
    extraction_rules = Column(JSONB, nullable=False)  # Rules for extracting data

    # Example
    example_input = Column(Text, nullable=True)
    example_output = Column(JSONB, nullable=True)

    # Usage statistics
    use_count = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<UpdateTemplate {self.name}>"