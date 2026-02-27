"""
User model for Police Assistant System.
"""

import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, Boolean, DateTime, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
import enum

from app.dependencies import Base


class UserRole(str, enum.Enum):
    """User roles in the system."""
    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    INVESTIGATOR = "investigator"
    OFFICER = "officer"
    ANALYST = "analyst"


class User(Base):
    """User model for authentication and authorization."""

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)

    # Profile information
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    badge_number = Column(String(50), unique=True, nullable=True)
    rank = Column(String(100), nullable=True)
    department = Column(String(255), nullable=True)

    # Role and permissions
    role = Column(String(50), nullable=False, default=UserRole.OFFICER.value)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_superuser = Column(Boolean, default=False, nullable=False)

    # MFA
    mfa_enabled = Column(Boolean, default=False, nullable=False)
    mfa_secret = Column(String(255), nullable=True)  # Encrypted

    # Zone assignments (stored as array of zone IDs for quick lookup)
    assigned_zone_ids = Column(ARRAY(UUID(as_uuid=True)), default=list)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_login_at = Column(DateTime, nullable=True)
    password_changed_at = Column(DateTime, nullable=True)

    # Relationships
    cases = relationship("Case", back_populates="assigned_officer", foreign_keys="Case.assigned_officer_id")
    activities = relationship("Activity", back_populates="user")
    documents = relationship("Document", back_populates="uploader")
    zone_assignments = relationship("ZoneAssignment", back_populates="user")

    # Session tracking
    failed_login_attempts = Column(Integer, default=0)  # Will add Integer import
    locked_until = Column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<User {self.username}>"

    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"

    def is_locked(self) -> bool:
        """Check if account is locked due to failed login attempts."""
        if self.locked_until is None:
            return False
        return datetime.utcnow() < self.locked_until


# Need to add Integer import
from sqlalchemy import Integer

# Update the model with the Integer column
User.failed_login_attempts = Column(Integer, default=0)