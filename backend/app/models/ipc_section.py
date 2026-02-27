"""
IPC Section model for Police Assistant System.
Reference data for Indian Penal Code sections.
"""

import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Table
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship

from app.dependencies import Base


# Association table for Case-IPC mapping
case_ipc_association = Table(
    'case_ipc_mapping',
    Base.metadata,
    Column('case_id', UUID(as_uuid=True), ForeignKey('cases.id', ondelete='CASCADE'), primary_key=True),
    Column('ipc_section_id', UUID(as_uuid=True), ForeignKey('ipc_sections.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow),
)


class IPCSection(Base):
    """Indian Penal Code Section reference model."""

    __tablename__ = "ipc_sections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Section identification
    section_number = Column(String(50), unique=True, nullable=False, index=True)
    section_name = Column(String(255), nullable=True)

    # Description
    description = Column(Text, nullable=False)
    full_text = Column(Text, nullable=True)  # Full legal text

    # Classification
    category = Column(String(100), nullable=True, index=True)  # missing_persons, theft, assault, etc.
    subcategory = Column(String(100), nullable=True)

    # Severity
    severity = Column(String(50), default="medium")  # minor, medium, severe, heinous
    is_cognizable = Column(Boolean, default=True)  # Police can arrest without warrant
    is_bailable = Column(Boolean, default=True)
    is_compoundable = Column(Boolean, default=False)  # Can be settled outside court

    # Punishment
    punishment_type = Column(String(100), nullable=True)  # imprisonment, fine, both
    min_imprisonment_years = Column(Integer, nullable=True)
    max_imprisonment_years = Column(Integer, nullable=True)
    min_fine = Column(Integer, nullable=True)
    max_fine = Column(Integer, nullable=True)
    is_death_penalty = Column(Boolean, default=False)
    is_life_imprisonment = Column(Boolean, default=False)

    # Search and matching
    keywords = Column(ARRAY(String), nullable=True)  # Keywords for semantic search
    common_terms = Column(ARRAY(String), nullable=True)  # Common terms associated
    examples = Column(Text, nullable=True)  # Example scenarios

    # Related sections
    related_sections = Column(ARRAY(String), nullable=True)  # Related IPC section numbers

    # AI-enhanced fields
    embedding_summary = Column(Text, nullable=True)  # Summary for embedding

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    cases = relationship(
        "Case",
        secondary=case_ipc_association,
        back_populates="ipc_sections"
    )

    def __repr__(self) -> str:
        return f"<IPCSection {self.section_number}>"

    def get_display_name(self) -> str:
        """Get display name with section number and name."""
        if self.section_name:
            return f"Section {self.section_number} - {self.section_name}"
        return f"Section {self.section_number}"


from sqlalchemy import Integer


class CaseIPCMapping(Base):
    """Explicit mapping between cases and IPC sections."""

    __tablename__ = "case_ipc_mappings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    ipc_section_id = Column(UUID(as_uuid=True), ForeignKey("ipc_sections.id", ondelete="CASCADE"), nullable=False, index=True)

    # Mapping details
    is_primary = Column(Boolean, default=False)  # Primary charge
    confidence_score = Column(Float, nullable=True)  # AI confidence score
    added_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    notes = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    case = relationship("Case", backref="ipc_mappings")
    ipc_section = relationship("IPCSection", backref="case_mappings")

    def __repr__(self) -> str:
        return f"<CaseIPCMapping case={self.case_id} ipc={self.ipc_section_id}>"


from sqlalchemy import Float
from sqlalchemy import Integer