"""
CCTV Camera model for Police Assistant System.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.dependencies import Base


class CCTVCamera(Base):
    """CCTV Camera model for zone surveillance."""

    __tablename__ = "cctv_cameras"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Zone association
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=True, index=True)

    # Camera identification
    name = Column(String(255), nullable=False)
    camera_id = Column(String(100), unique=True, nullable=False)

    # Location
    location = Column(String(500), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(Text, nullable=True)

    # Camera details
    camera_type = Column(String(50), default="fixed")  # fixed, ptz, dome, etc.
    manufacturer = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)

    # Network configuration (encrypted)
    ip_address = Column(String(255), nullable=True)  # Encrypted
    port = Column(Integer, nullable=True)
    stream_url = Column(String(500), nullable=True)  # Encrypted
    stream_protocol = Column(String(20), default="rtsp")  # rtsp, http, etc.

    # Authentication (encrypted)
    username = Column(String(255), nullable=True)  # Encrypted
    password = Column(String(255), nullable=True)  # Encrypted

    # Camera capabilities
    resolution = Column(String(20), default="1080p")
    fps = Column(Integer, default=25)
    has_audio = Column(Boolean, default=False)
    has_night_vision = Column(Boolean, default=True)
    field_of_view = Column(Integer, nullable=True)  # Degrees

    # Recording settings
    recording_enabled = Column(Boolean, default=True)
    recording_mode = Column(String(50), default="continuous")  # continuous, motion, scheduled
    retention_days = Column(Integer, default=30)

    # Storage
    storage_type = Column(String(50), default="nvr")  # nvr, cloud, local
    storage_path = Column(String(500), nullable=True)

    # Status
    status = Column(String(50), default="inactive")  # active, inactive, maintenance, offline
    last_heartbeat = Column(DateTime, nullable=True)
    last_frame_capture = Column(DateTime, nullable=True)

    # Health metrics
    uptime_percentage = Column(Float, default=0.0)
    total_recordings = Column(Integer, default=0)
    storage_used_gb = Column(Float, default=0.0)

    # Additional metadata
    metadata = Column(JSONB, nullable=True)
    notes = Column(Text, nullable=True)

    # Timestamps
    installed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Soft delete
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)

    # Relationships
    zone = relationship("Zone", back_populates="cctv_cameras")

    def __repr__(self) -> str:
        return f"<CCTVCamera {self.name}>"

    def is_online(self) -> bool:
        """Check if camera is online based on last heartbeat."""
        if self.last_heartbeat is None:
            return False
        # Consider offline if no heartbeat for 5 minutes
        return (datetime.utcnow() - self.last_heartbeat).total_seconds() < 300


from sqlalchemy import Float


class CCTVRecording(Base):
    """CCTV Recording model for tracking recorded footage."""

    __tablename__ = "cctv_recordings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    camera_id = Column(UUID(as_uuid=True), ForeignKey("cctv_cameras.id"), nullable=False, index=True)

    # Recording details
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)

    # File information
    file_path = Column(String(500), nullable=False)
    file_size_mb = Column(Float, nullable=True)
    file_format = Column(String(20), default="mp4")

    # Recording metadata
    recording_type = Column(String(50), default="scheduled")  # scheduled, motion, manual
    quality = Column(String(20), default="high")  # low, medium, high

    # Event tagging
    has_event = Column(Boolean, default=False)
    event_type = Column(String(100), nullable=True)  # motion, alarm, manual_tag
    event_description = Column(Text, nullable=True)

    # AI analysis
    is_analyzed = Column(Boolean, default=False)
    analysis_result = Column(JSONB, nullable=True)
    analysis_confidence = Column(Float, nullable=True)

    # Status
    is_archived = Column(Boolean, default=False)
    archive_path = Column(String(500), nullable=True)
    retention_until = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    camera = relationship("CCTVCamera", backref="recordings")

    def __repr__(self) -> str:
        return f"<CCTVRecording {self.camera_id} {self.start_time}>"