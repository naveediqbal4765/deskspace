"""StoreSetting model for DeskSpace backend."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, DateTime, String, Text, text
from sqlmodel import Field, SQLModel


class StoreSetting(SQLModel, table=True):
    """StoreSetting database model.

    Table: store_settings
    Primary key: UUID
    Stores key-value configuration pairs for the store.
    The key field is unique to prevent duplicate settings.
    """

    __tablename__ = "store_settings"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    key: str = Field(
        sa_column=Column(String(100), nullable=False, unique=True),
    )
    value: str = Field(
        sa_column=Column(Text, nullable=False),
    )
    description: Optional[str] = Field(
        default=None,
        sa_column=Column(String(255), nullable=True),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(timezone.utc),
            server_default=text("now()"),
            onupdate=lambda: datetime.now(timezone.utc),
        ),
    )