"""Security utilities for DeskSpace backend.

Provides password hashing/verification using pwdlib with Argon2,
and JWT access token creation/decoding using PyJWT.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from deskspace_backend.core.config import settings

# Initialize password hasher with Argon2
_password_hasher = PasswordHash((Argon2Hasher(),))


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2.

    Args:
        plain_password: The plaintext password to hash.

    Returns:
        The hashed password string.
    """
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a hashed password.

    Args:
        plain_password: The plaintext password to verify.
        hashed_password: The hashed password to compare against.

    Returns:
        True if the password matches, False otherwise.
    """
    return _password_hasher.verify(plain_password, hashed_password)


def create_access_token(
    subject: uuid.UUID,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a JWT access token.

    Args:
        subject: The user ID to encode as the token subject.
        expires_delta: Optional custom expiration duration.
            Defaults to the configured access_token_expire_minutes.

    Returns:
        The encoded JWT access token string.
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)

    now = datetime.now(timezone.utc)
    expire = now + expires_delta

    payload: dict[str, Any] = {
        "sub": str(subject),
        "exp": expire,
        "iat": now,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token.

    Args:
        token: The JWT token string to decode.

    Returns:
        The decoded token payload as a dictionary.

    Raises:
        jwt.ExpiredSignatureError: If the token has expired.
        jwt.InvalidTokenError: If the token is invalid, malformed,
            or missing required claims (sub, exp, iat).
    """
    return jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp", "iat"]},
    )


def get_token_subject(token: str) -> uuid.UUID | None:
    """Extract the user ID (subject) from a JWT access token.

    Args:
        token: The JWT token string.

    Returns:
        The user ID as a UUID if the token is valid, None otherwise.
    """
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")
        if not isinstance(subject, str):
            return None
        return uuid.UUID(subject)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None
