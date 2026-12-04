"""Product model for DeskSpace backend."""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlmodel import Field, SQLModel


class Product(SQLModel, table=True):
    """Product database model.

    Table: products
    Primary key: UUID
    Price stored as NUMERIC(10, 2) — never use float for money.
    Soft-deactivation via is_active (no deleted_at).
    """

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint(
            "price > 0",
            name="ck_products_price_positive",
        ),
        CheckConstraint(
            "stock_quantity >= 0",
            name="ck_products_stock_quantity_not_negative",
        ),
        Index(
            "ix_products_category_id",
            "category_id",
        ),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    name: str = Field(
        sa_column=Column(String(200), nullable=False),
    )
    slug: str = Field(
        sa_column=Column(String(220), nullable=False, unique=True),
    )
    sku: str = Field(
        sa_column=Column(String(50), nullable=False, unique=True),
    )
    description: Optional[str] = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    price: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    stock_quantity: int = Field(
        default=0,
        sa_column=Column(Integer, nullable=False, default=0),
    )
    image_path: Optional[str] = Field(
        default=None,
        sa_column=Column(String(500), nullable=True),
    )
    category_id: uuid.UUID = Field(
        sa_column=Column(
            ForeignKey("categories.id", ondelete="RESTRICT"),
            nullable=False,
        ),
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