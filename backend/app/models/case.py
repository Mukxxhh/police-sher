"""
Case model for Police Assistant System.
"""

import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey, Enum as SQLEnum, Date
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import relationship
import enum

from app.dependencies import Base


class CaseStatus(str, enum.Enum):
    """Case status enumeration."""
    NEW = "new"
    UNDER_INVESTIGATION = "under_investigation"
    PENDING_VERIFICATION = "pending_verification"
    CHARGESHEET_FILED = "chargesheet_filed"
    CLOSED_SOLVED = "closed_solved"
    CLOSED_UNSOLVED = "closed_unsolved"
    TRANSFERRED = "transferred"
    SUSPENDED = "suspended"


class CasePriority(str, enum.Enum):
    """Case priority enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CaseCategory(str, enum.Enum):
    """Case category enumeration."""
    MISSING_PERSON = "missing_person"
    THEFT = "theft"
    ASSAULT = "assault"
    ROBBERY = "robbery"
    FRAUD = "fraud"
    MURDER = "murder"
    TRAFFIC = "traffic"
    CYBERCRIME = "cybercrime"
    OTHER = "other"


class Case(Base):
    """Case model for storing case information."""

    __tablename__ = "cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Case identification
    case_number = Column(String(100), unique=True, nullable=False, index=True)
    fir_number = Column(String(100), nullable=True, index=True)

    # Classification
    category = Column(String(50), nullable=False, default=CaseCategory.OTHER.value)
    status = Column(String(50), nullable=False, default=CaseStatus.NEW.value, index=True)
    priority = Column(String(20), nullable=False, default=CasePriority.MEDIUM.value)

    # Basic information
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)

    # Location
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=True, index=True)
    location = Column(String(500), nullable=True)
    latitude = Column(Float, nullable=True)  # Will add Float import
    longitude = Column(Float, nullable=True)

    # Date/time information
    incident_date = Column(Date, nullable=True)
    incident_time = Column(String(10), nullable=True)  # HH:MM format
    reported_date = Column(Date, nullable=False, default=datetime.utcnow().date)
    reported_time = Column(String(10), nullable=True)

    # Assignment
    assigned_officer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    assigned_station_id = Column(UUID(as_uuid=True), ForeignKey("stations.id"), nullable=True)

    # People involved
    complainant_name = Column(String(255), nullable=True)
    complainant_contact = Column(String(50), nullable=True)  # Encrypted
    victim_name = Column(String(255), nullable=True)
    victim_details = Column(JSONB, nullable=True)  # Structured victim information
    suspect_name = Column(String(255), nullable=True)
    suspect_details = Column(JSONB, nullable=True)  # Structured suspect information
    witnesses = Column(JSONB, nullable=True)  # List of witness information

    # AI-generated fields
    summary = Column(Text, nullable=True)  # AI-generated case summary
    highlights = Column(JSONB, nullable=True)  # Key highlights extracted by AI
    ipc_sections = Column(ARRAY(UUID(as_uuid=True)), nullable=True)  # Related IPC sections
    status_verified = Column(Boolean, default=False, nullable=False)
    last_verified_at = Column(DateTime, nullable=True)
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Status tracking
    status_history = Column(JSONB, nullable=True)  # Track status changes

    # Statistics
    total_updates = Column(Integer, default=0)
    last_activity_at = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    closed_at = Column(DateTime, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Relationships
    zone = relationship("Zone", back_populates="cases")
    assigned_officer = relationship("User", back_populates="cases", foreign_keys=[assigned_officer_id])
    documents = relationship("Document", back_populates="case")
    activities = relationship("Activity", back_populates="case")
    ipc_mappings = relationship("CaseIPCMapping", back_populates="case")

    def __repr__(self) -> str:
        return f"<Case {self.case_number}>"

    @property
    def days_open(self) -> int:
        """Calculate days since case was opened."""
        if self.closed_at:
            return (self.closed_at - self.created_at).days
        return (datetime.utcnow() - self.created_at).days

    def add_status_change(self, old_status: str, new_status: str, user_id: str, notes: str = None) -> None:
        """Add a status change to history."""
        if self.status_history is None:
            self.status_history = []

        self.status_history.append({
            "from": old_status,
            "to": new_status,
            "changed_at": datetime.utcnow().isoformat(),
            "changed_by": str(user_id),
            "notes": notes,
        })


# Add Float import
from sqlalchemy import Float


class CaseTimeline(Base):
    """Timeline entries for case progress tracking."""

    __tablename__ = "case_timeline"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"), nullable=False, index=True)
    entry_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    entry_type = Column(String(50), default="update")  # update, evidence, status_change, note
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    case = relationship("Case", backref="timeline_entries")
    user = relationship("User")