"""
Document model for Police Assistant System.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey, BigInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.dependencies import Base


class DocumentType:
    """Document type constants."""
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    IMAGE = "image"
    TEXT = "text"
    AUDIO = "audio"
    VIDEO = "video"
    OTHER = "other"


class DocumentStatus:
    """Document processing status constants."""
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    QUARANTINED = "quarantined"


class Document(Base):
    """Document model for storing uploaded documents."""

    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Document identification
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False)  # pdf, docx, xlsx, image, etc.
    mime_type = Column(String(100), nullable=True)

    # Storage information
    storage_path = Column(String(1000), nullable=False)  # Path in MinIO/S3
    file_size = Column(BigInteger, nullable=False)  # Size in bytes
    checksum = Column(String(64), nullable=False)  # SHA-256 hash

    # Processing status
    status = Column(String(50), nullable=False, default=DocumentStatus.PENDING)
    processing_error = Column(Text, nullable=True)
    processed_at = Column(DateTime, nullable=True)

    # Extracted content
    extracted_text = Column(Text, nullable=True)
    extracted_metadata = Column(JSONB, nullable=True)

    # Embedding status
    is_embedded = Column(Boolean, default=False, nullable=False)
    embedding_ids = Column(JSONB, nullable=True)  # List of vector IDs in Qdrant

    # Associations
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"), nullable=True, index=True)
    zone_id = Column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=True, index=True)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Security
    is_encrypted = Column(Boolean, default=True, nullable=False)
    encryption_key_id = Column(String(100), nullable=True)
    is_confidential = Column(Boolean, default=True, nullable=False)

    # Access control
    access_level = Column(String(50), default="restricted")  # public, restricted, confidential

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Soft delete
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Relationships
    case = relationship("Case", back_populates="documents")
    zone = relationship("Zone", back_populates="documents")
    uploader = relationship("User", back_populates="documents", foreign_keys=[uploaded_by])

    def __repr__(self) -> str:
        return f"<Document {self.original_filename}>"

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.file_size / (1024 * 1024)


class DocumentChunk(Base):
    """Document chunk for vector storage."""

    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False, index=True)

    # Chunk information
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    chunk_metadata = Column(JSONB, nullable=True)

    # Vector information
    vector_id = Column(String(100), nullable=True)  # ID in Qdrant
    embedding_model = Column(String(100), nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    document = relationship("Document", backref="chunks")