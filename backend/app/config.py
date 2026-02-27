"""
Configuration management for the Police Assistant System.
Supports environment variables and secure secrets management.
"""

import os
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "Police Assistant API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development, staging, production

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/police_assistant"
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None

    # Security
    SECRET_KEY: str = Field(default="change-me-in-production-with-secure-key")
    JWT_SECRET_KEY: str = Field(default="change-me-in-production-jwt-key")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Encryption
    ENCRYPTION_KEY: Optional[str] = None  # AES-256 key (base64 encoded)

    # Keycloak
    KEYCLOAK_URL: str = "http://localhost:8080"
    KEYCLOAK_REALM: str = "police-assistant"
    KEYCLOAK_CLIENT_ID: str = "police-assistant-api"
    KEYCLOAK_CLIENT_SECRET: Optional[str] = None

    # Ollama (Local LLM)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_TIMEOUT: int = 300  # 5 minutes for long generations

    # Qdrant (Vector DB)
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "police_assistant"
    QDRANT_API_KEY: Optional[str] = None

    # Whisper (Speech-to-Text)
    WHISPER_MODEL: str = "large-v3"
    WHISPER_DEVICE: str = "cuda"  # cuda or cpu
    WHISPER_LANGUAGE: str = "en"  # Default language, supports multi-lingual

    # MinIO (File Storage)
    MINIO_URL: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "police-documents"
    MINIO_SECURE: bool = False

    # Dropbox Integration
    DROPBOX_APP_KEY: Optional[str] = None
    DROPBOX_APP_SECRET: Optional[str] = None
    DROPBOX_REFRESH_TOKEN: Optional[str] = None

    # File Upload
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_EXTENSIONS: List[str] = [
        ".pdf", ".doc", ".docx", ".xls", ".xlsx",
        ".txt", ".csv", ".jpg", ".jpeg", ".png"
    ]

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds

    # Audit
    AUDIT_LOG_PATH: str = "/var/log/police-assistant/audit.log"
    AUDIT_RETENTION_DAYS: int = 365

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()