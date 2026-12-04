"""User model for DeskSpace backend."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, String, text
from sqlmodel import Column, Field, SQLModel

from deskspace_backend.models.enums import UserRole


class User(SQLModel, table=True):
    """User database model.

    Table: users
    Primary key: UUID
    Soft-deactivation via is_active (no deleted_at).
    """

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "email = LOWER(email)",
            name="ck_users_email_lowercase",
        ),
        Index(
            "uq_users_email_lower",
            text("LOWER(email)"),
            unique=True,
        ),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    email: str = Field(
        sa_column=Column(String(255), nullable=False),
    )
    password_hash: str = Field(
        sa_column=Column(String(255), nullable=False),
    )
    first_name: str = Field(
        sa_column=Column(String(100), nullable=False),
    )
    last_name: str = Field(
        sa_column=Column(String(100), nullable=False),
    )
    role: UserRole = Field(
        default=UserRole.customer,
    )
    is_active: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(timezone.utc),
        ),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(timezone.utc),
            onupdate=lambda: datetime.now(timezone.utc),
        ),
    )