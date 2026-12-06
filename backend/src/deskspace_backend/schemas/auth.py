"""Authentication schemas for DeskSpace backend."""

import uuid
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from deskspace_backend.models.enums import UserRole

if TYPE_CHECKING:
    from deskspace_backend.models.user import User


def _strip_and_reject_blank(
    value: str | None,
    field_label: str,
) -> str:
    """Strip whitespace and reject null or blank strings."""
    if value is None:
        raise ValueError(f"{field_label} must not be null.")

    stripped = value.strip()

    if not stripped:
        raise ValueError(f"{field_label} must not be empty or blank.")

    return stripped


def _normalize_email(value: str | None) -> str:
    """Normalize email by trimming and lowercasing."""
    if value is None:
        raise ValueError("Email must not be null.")

    normalized = value.strip().lower()

    if not normalized:
        raise ValueError("Email must not be empty or blank.")

    return normalized


class RegistrationRequest(BaseModel):
    """Schema for user registration.

    Accepts name, email, and password for creating a new customer account.
    Email is normalized (trimmed and lowercased).
    Blank names and passwords are rejected.
    """

    name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Full name (1-200 characters).",
    )
    email: EmailStr = Field(
        ...,
        description="Valid email address.",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password (8-128 characters).",
    )

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank names."""
        return _strip_and_reject_blank(value, "Name")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str | None) -> str:
        """Normalize email by trimming and lowercasing."""
        return _normalize_email(value)

    @field_validator("password", mode="before")
    @classmethod
    def validate_password(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank passwords."""
        return _strip_and_reject_blank(value, "Password")


class LoginRequest(BaseModel):
    """Schema for user login.

    Accepts email and password for authentication.
    Email is normalized (trimmed and lowercased).
    Blank passwords are rejected.
    """

    email: EmailStr = Field(
        ...,
        description="Valid email address.",
    )
    password: str = Field(
        ...,
        min_length=1,
        description="Password.",
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str | None) -> str:
        """Normalize email by trimming and lowercasing."""
        return _normalize_email(value)

    @field_validator("password", mode="before")
    @classmethod
    def validate_password(cls, value: str | None) -> str:
        """Reject null or blank passwords."""
        if value is None:
            raise ValueError("Password must not be null.")
        if not value:
            raise ValueError("Password must not be empty.")
        return value


class UserResponse(BaseModel):
    """Public response schema for user data.

    Exposes only safe public fields: id, name, email, and role.
    Never exposes password hashes or internal session data.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    role: UserRole

    @classmethod
    def from_user_model(cls, user: "User") -> "UserResponse":  # noqa: F821
        """Create a UserResponse from a User model instance.

        Combines first_name and last_name into a single name field.
        """
        full_name = f"{user.first_name} {user.last_name}".strip()
        return cls(
            id=user.id,
            name=full_name,
            email=user.email,
            role=user.role,
        )