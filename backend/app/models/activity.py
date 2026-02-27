"""
Activity model for Police Assistant System.
Tracks user activities and case events.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.dependencies import Base


class ActivityType:
    """Activity type constants."""
    # Case activities
    CASE_CREATED = "case_created"
    CASE_UPDATED = "case_updated"
    CASE_STATUS_CHANGED = "case_status_changed"
    CASE_ASSIGNED = "case_assigned"
    CASE_VERIFIED = "case_verified"

    # Document activities
    DOCUMENT_UPLOADED = "document_uploaded"
    DOCUMENT_PROCESSED = "document_processed"
    DOCUMENT_DOWNLOADED = "document_downloaded"
    DOCUMENT_DELETED = "document_deleted"

    # Query activities
    QUERY_EXECUTED = "query_executed"
    VOICE_QUERY = "voice_query"

    # Update activities
    UPDATE_SUBMITTED = "update_submitted"
    UPDATE_CONFIRMED = "update_confirmed"
    UPDATE_REJECTED = "update_rejected"

    # Zone activities
    ZONE_ASSIGNED = "zone_assigned"
    ZONE_VERIFICATION = "zone_verification"

    # AI activities
    SUMMARIZATION = "summarization"
    EMBEDDING_GENERATED = "embedding_generated"

    # User activities
    LOGIN = "login"
    LOGOUT = "logout"
    PROFILE_UPDATED = "profile_updated"


class Activity(Base):
    """Activity log model for tracking user actions."""

    __tablename__ = "activities"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Activity identification
    activity_type = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)

    # Associations
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"), nullable=True, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=True)

    # Activity details
    details = Column(JSONB, nullable=True)  # Additional structured data
    metadata = Column(JSONB, nullable=True)  # Metadata like IP, user agent, etc.

    # Source information
    source_type = Column(String(50), default="web")  # web, mobile, api, voice
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)

    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    user = relationship("User", back_populates="activities")
    case = relationship("Case", back_populates="activities")
    zone = relationship("Zone", back_populates="activities")

    def __repr__(self) -> str:
        return f"<Activity {self.activity_type} by {self.user_id}>"


class Notification(Base):
    """Notification model for user notifications."""

    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Notification details
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=False)  # info, warning, error, success

    # Associations
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"), nullable=True)
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=True)

    # Reference
    reference_type = Column(String(50), nullable=True)  # case, document, update, etc.
    reference_id = Column(UUID(as_uuid=True), nullable=True)

    # Status
    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", backref="notifications")