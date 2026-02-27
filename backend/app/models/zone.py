"""
Zone model for Police Assistant System.
Implements zone-based case management and officer assignments.
"""

import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.dependencies import Base


class Station(Base):
    """Police station model."""

    __tablename__ = "stations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Station information
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)

    # Location
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    pincode = Column(String(20), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Contact
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)

    # Jurisdiction
    jurisdiction_area = Column(JSONB, nullable=True)  # GeoJSON polygon

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    zones = relationship("Zone", back_populates="station")

    def __repr__(self) -> str:
        return f"<Station {self.name}>"


# Add Float import
from sqlalchemy import Float


class Zone(Base):
    """Zone model for zone-based case management."""

    __tablename__ = "zones"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Zone identification
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)

    # Geographic boundaries (GeoJSON format)
    boundaries = Column(JSONB, nullable=True)  # GeoJSON Polygon

    # Station association
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.id"), nullable=True)
    station = relationship("Station", back_populates="zones")

    # Zone metadata
    zone_type = Column(String(50), default="patrol")  # patrol, investigation, special
    population = Column(Integer, nullable=True)  # Estimated population
    area_sq_km = Column(Float, nullable=True)  # Area in square kilometers

    # Statistics (cached)
    total_cases = Column(Integer, default=0)
    open_cases = Column(Integer, default=0)
    pending_cases = Column(Integer, default=0)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    cases = relationship("Case", back_populates="zone")
    cctv_cameras = relationship("CCTVCamera", back_populates="zone")
    assignments = relationship("ZoneAssignment", back_populates="zone")
    documents = relationship("Document", back_populates="zone")
    activities = relationship("Activity", back_populates="zone")

    def __repr__(self) -> str:
        return f"<Zone {self.name} ({self.code})>"


class ZoneAssignment(Base):
    """Zone-Officer assignment model."""

    __tablename__ = "zone_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Associations
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)

    # Assignment role
    role = Column(String(50), default="officer")  # primary, secondary, supervisor

    # Assignment details
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    assigned_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    zone = relationship("Zone", back_populates="assignments")
    user = relationship("User", back_populates="zone_assignments", foreign_keys=[user_id])
    assigner = relationship("User", foreign_keys=[assigned_by])

    def __repr__(self) -> str:
        return f"<ZoneAssignment zone={self.zone_id} user={self.user_id}>"


from sqlalchemy import Integer, Float


class ZoneStatistics(Base):
    """Zone statistics cache for quick access."""

    __tablename__ = "zone_statistics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=False, unique=True)

    # Date of statistics
    stat_date = Column(Date, default=datetime.utcnow().date, nullable=False)

    # Case counts
    total_cases = Column(Integer, default=0)
    new_cases = Column(Integer, default=0)
    open_cases = Column(Integer, default=0)
    closed_cases = Column(Integer, default=0)
    pending_cases = Column(Integer, default=0)

    # Category breakdown
    missing_persons = Column(Integer, default=0)
    theft_cases = Column(Integer, default=0)
    assault_cases = Column(Integer, default=0)
    robbery_cases = Column(Integer, default=0)
    fraud_cases = Column(Integer, default=0)
    other_cases = Column(Integer, default=0)

    # Priority breakdown
    critical_cases = Column(Integer, default=0)
    high_priority_cases = Column(Integer, default=0)
    medium_priority_cases = Column(Integer, default=0)
    low_priority_cases = Column(Integer, default=0)

    # Activity metrics
    cases_verified = Column(Integer, default=0)
    documents_uploaded = Column(Integer, default=0)
    updates_submitted = Column(Integer, default=0)

    # Trend data
    cases_trend = Column(JSONB, nullable=True)  # Daily case counts for trend analysis
    category_trend = Column(JSONB, nullable=True)  # Category-wise trends

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationship
    zone = relationship("Zone", backref="statistics")

    def __repr__(self) -> str:
        return f"<ZoneStatistics zone={self.zone_id} date={self.stat_date}>"


from sqlalchemy import Date