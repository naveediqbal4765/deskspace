"""OrderSequence model for DeskSpace backend."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Column, DateTime, Integer, text
from sqlmodel import Field, SQLModel


class OrderSequence(SQLModel, table=True):
    """OrderSequence database model.

    Table: order_sequences
    Primary key: UUID

    Tracks the last allocated order number per year for atomic
    sequence generation. The year field is unique to ensure one
    sequence per year. Check constraints ensure year is within a
    sensible range and last_value is non-negative.
    """

    __tablename__ = "order_sequences"
    __table_args__ = (
        CheckConstraint(
            "year >= 2000 AND year <= 9999",
            name="ck_order_sequences_year_range",
        ),
        CheckConstraint(
            "last_value >= 0 AND last_value <= 999999",
            name="ck_order_sequences_last_value_range",
        ),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    year: int = Field(
        sa_column=Column(Integer, nullable=False, unique=True),
    )
    last_value: int = Field(
    default=0,
    sa_column=Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
        ),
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