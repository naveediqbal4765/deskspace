"""Address model for DeskSpace backend."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlmodel import Field, SQLModel


class Address(SQLModel, table=True):
    """Address database model.

    Table: addresses
    Primary key: UUID
    Each address belongs to a user (ON DELETE RESTRICT).
    One address per user can be marked as default.
    """

    __tablename__ = "addresses"
    __table_args__ = (
        Index(
            "ix_addresses_user_id",
            "user_id",
        ),
        Index(
            "uq_addresses_one_default_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("is_default IS TRUE"),
        ),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    user_id: uuid.UUID = Field(
        sa_column=Column(
            ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
    )
    full_name: str = Field(
        sa_column=Column(String(150), nullable=False),
    )
    phone: str = Field(
        sa_column=Column(String(30), nullable=False),
    )
    address_line: str = Field(
        sa_column=Column(String(500), nullable=False),
    )
    city: str = Field(
        sa_column=Column(String(100), nullable=False),
    )
    postal_code: Optional[str] = Field(
        default=None,
        sa_column=Column(String(20), nullable=True),
    )
    is_default: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, default=False),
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