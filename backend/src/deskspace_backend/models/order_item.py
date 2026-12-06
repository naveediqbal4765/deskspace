"""OrderItem model for DeskSpace backend."""

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from deskspace_backend.models.order import Order

from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    text,
)
from sqlmodel import Field, Relationship, SQLModel


class OrderItem(SQLModel, table=True):
    """OrderItem database model.

    Table: order_items
    Primary key: UUID
    Product name, SKU, and unit price are historical snapshots.
    They must remain stored even if the product's details change.
    """

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_order_items_quantity_positive",
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="ck_order_items_unit_price_not_negative",
        ),
        CheckConstraint(
            "total_price >= 0",
            name="ck_order_items_total_price_not_negative",
        ),
        CheckConstraint(
            "total_price = unit_price * quantity",
            name="ck_order_items_total_price_matches_quantity",
        ),
        Index(
            "ix_order_items_order_id",
            "order_id",
        ),
        Index(
            "ix_order_items_product_id",
            "product_id",
        ),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    order_id: uuid.UUID = Field(
        sa_column=Column(
            ForeignKey("orders.id", ondelete="RESTRICT"),
            nullable=False,
        ),
    )
    product_id: Optional[uuid.UUID] = Field(
        default=None,
        sa_column=Column(
            ForeignKey("products.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    product_name: str = Field(
        sa_column=Column(String(200), nullable=False),
    )
    product_sku: str = Field(
        sa_column=Column(String(50), nullable=False),
    )
    unit_price: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    quantity: int = Field(
        sa_column=Column(Integer, nullable=False),
    )
    total_price: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )

    # Relationships
    order: "Order" = Relationship(back_populates="items")
