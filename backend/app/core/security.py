"""
Security utilities for encryption, hashing, and secure operations.
Implements AES-256-GCM for data encryption and Argon2id for password hashing.
"""

import os
import base64
import secrets
from datetime import datetime, timedelta
from typing import Optional, Any
import hashlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
from passlib.context import CryptContext
from jose import jwt
import structlog

from app.config import settings


logger = structlog.get_logger()

# Password hashing context with Argon2id
pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto",
    argon2__time_cost=3,
    argon2__memory_cost=65536,
    argon2__parallelism=4,
    argon2__hash_len=32,
    argon2__salt_len=16,
)

# Encryption key (should be loaded from Vault in production)
_encryption_key: Optional[bytes] = None
_aesgcm: Optional[AESGCM] = None


def setup_encryption() -> None:
    """Initialize encryption key from settings or generate one."""
    global _encryption_key, _aesgcm

    if settings.ENCRYPTION_KEY:
        # Decode base64-encoded key
        _encryption_key = base64.b64decode(settings.ENCRYPTION_KEY)
    else:
        # Generate a new key for development (should not be used in production)
        if settings.ENVIRONMENT == "production":
            raise RuntimeError("ENCRYPTION_KEY must be set in production environment")
        _encryption_key = AESGCM.generate_key(bit_length=256)
        logger.warning(
            "Using auto-generated encryption key - NOT SECURE FOR PRODUCTION"
        )

    _aesgcm = AESGCM(_encryption_key)
    logger.info("Encryption initialized successfully")


def get_encryption_key() -> bytes:
    """Get the current encryption key."""
    if _encryption_key is None:
        raise RuntimeError("Encryption not initialized")
    return _encryption_key


def encrypt_data(plaintext: bytes, associated_data: Optional[bytes] = None) -> str:
    """
    Encrypt data using AES-256-GCM.
    Returns base64-encoded ciphertext with nonce prepended.
    """
    if _aesgcm is None:
        raise RuntimeError("Encryption not initialized")

    # Generate random nonce (12 bytes for GCM)
    nonce = secrets.token_bytes(12)

    # Encrypt the data
    ciphertext = _aesgcm.encrypt(nonce, plaintext, associated_data)

    # Combine nonce and ciphertext, then base64 encode
    encrypted = nonce + ciphertext
    return base64.b64encode(encrypted).decode("utf-8")


def decrypt_data(encrypted_data: str, associated_data: Optional[bytes] = None) -> bytes:
    """
    Decrypt data encrypted with AES-256-GCM.
    Expects base64-encoded ciphertext with nonce prepended.
    """
    if _aesgcm is None:
        raise RuntimeError("Encryption not initialized")

    # Decode base64
    encrypted = base64.b64decode(encrypted_data.encode("utf-8"))

    # Extract nonce (first 12 bytes) and ciphertext
    nonce = encrypted[:12]
    ciphertext = encrypted[12:]

    # Decrypt the data
    plaintext = _aesgcm.decrypt(nonce, ciphertext, associated_data)
    return plaintext


def encrypt_string(plaintext: str, associated_data: Optional[str] = None) -> str:
    """Encrypt a string and return base64-encoded ciphertext."""
    ad = associated_data.encode("utf-8") if associated_data else None
    return encrypt_data(plaintext.encode("utf-8"), ad)


def decrypt_string(encrypted_data: str, associated_data: Optional[str] = None) -> str:
    """Decrypt a base64-encoded ciphertext to string."""
    ad = associated_data.encode("utf-8") if associated_data else None
    return decrypt_data(encrypted_data, ad).decode("utf-8")


def hash_password(password: str) -> str:
    """Hash a password using Argon2id."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    user_id: str,
    role: str,
    zone_ids: Optional[list[str]] = None,
    additional_claims: Optional[dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    expire = datetime.utcnow() + expires_delta
    now = datetime.utcnow()

    to_encode = {
        "sub": user_id,
        "role": role,
        "exp": expire,
        "iat": now,
        "type": "access",
    }

    if zone_ids:
        to_encode["zones"] = zone_ids

    if additional_claims:
        to_encode.update(additional_claims)

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def create_refresh_token(
    user_id: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT refresh token."""
    if expires_delta is None:
        expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    expire = datetime.utcnow() + expires_delta
    now = datetime.utcnow()

    to_encode = {
        "sub": user_id,
        "exp": expire,
        "iat": now,
        "type": "refresh",
    }

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def generate_api_key() -> str:
    """Generate a secure API key."""
    prefix = "pa_"  # police assistant prefix
    key = secrets.token_urlsafe(32)
    return f"{prefix}{key}"


def hash_data(data: str, algorithm: str = "sha256") -> str:
    """Create a hash of data for integrity verification."""
    if algorithm == "sha256":
        return hashlib.sha256(data.encode()).hexdigest()
    elif algorithm == "sha512":
        return hashlib.sha512(data.encode()).hexdigest()
    else:
        raise ValueError(f"Unsupported hash algorithm: {algorithm}")


def constant_time_compare(a: str, b: str) -> bool:
    """Compare two strings in constant time to prevent timing attacks."""
    return secrets.compare_digest(a, b)


class SecureSession:
    """Secure session management with encryption."""

    def __init__(self, session_id: Optional[str] = None):
        self.session_id = session_id or generate_secure_token()
        self.data: dict[str, Any] = {}
        self.created_at = datetime.utcnow()
        self.last_accessed = datetime.utcnow()

    def set(self, key: str, value: Any) -> None:
        """Set a session value."""
        self.data[key] = value
        self.last_accessed = datetime.utcnow()

    def get(self, key: str, default: Any = None) -> Any:
        """Get a session value."""
        self.last_accessed = datetime.utcnow()
        return self.data.get(key, default)

    def delete(self, key: str) -> None:
        """Delete a session value."""
        self.data.pop(key, None)
        self.last_accessed = datetime.utcnow()

    def clear(self) -> None:
        """Clear all session data."""
        self.data.clear()
        self.last_accessed = datetime.utcnow()

    def encrypt_session(self) -> str:
        """Encrypt session data for storage."""
        import json
        session_dict = {
            "id": self.session_id,
            "data": self.data,
            "created_at": self.created_at.isoformat(),
            "last_accessed": self.last_accessed.isoformat(),
        }
        return encrypt_string(json.dumps(session_dict))

    @classmethod
    def decrypt_session(cls, encrypted: str) -> "SecureSession":
        """Decrypt session data from storage."""
        import json
        session_dict = json.loads(decrypt_string(encrypted))
        session = cls(session_dict["id"])
        session.data = session_dict["data"]
        session.created_at = datetime.fromisoformat(session_dict["created_at"])
        session.last_accessed = datetime.fromisoformat(session_dict["last_accessed"])
        return session