"""Order model for DeskSpace backend."""

import enum
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from deskspace_backend.models.order_item import OrderItem

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    text,
)
from sqlmodel import Field, Relationship, SQLModel


class OrderStatus(str, enum.Enum):
    """Order status enumeration.

    Values:
        pending: Order placed, awaiting confirmation.
        confirmed: Order confirmed by the store.
        processing: Order is being prepared for shipment.
        shipped: Order has been shipped.
        delivered: Order has been delivered.
        cancelled: Order has been cancelled.
    """

    pending = "pending"
    confirmed = "confirmed"
    processing = "processing"
    shipped = "shipped"
    delivered = "delivered"
    cancelled = "cancelled"


class PaymentMethod(str, enum.Enum):
    """Payment method enumeration.

    Values:
        cod: Cash on delivery (currently the only supported method).
    """

    cod = "cod"


class PaymentStatus(str, enum.Enum):
    """Payment status enumeration.

    Values:
        pending: Payment not yet processed.
        paid: Payment completed successfully.
        failed: Payment attempt failed.
        refunded: Payment has been refunded.
    """

    pending = "pending"
    paid = "paid"
    failed = "failed"
    refunded = "refunded"


class Order(SQLModel, table=True):
    """Order database model.

    Table: orders
    Primary key: UUID
    Money fields stored as NUMERIC(10, 2) — never use float for money.
    Delivery snapshot fields preserve address info at time of order,
    even if the source address is later deleted (ON DELETE SET NULL).
    """

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "subtotal >= 0",
            name="ck_orders_subtotal_not_negative",
        ),
        CheckConstraint(
            "shipping_fee >= 0",
            name="ck_orders_shipping_fee_not_negative",
        ),
        CheckConstraint(
            "total >= 0",
            name="ck_orders_total_not_negative",
        ),
        CheckConstraint(
            "total = subtotal + shipping_fee",
            name="ck_orders_total_equals_subtotal_plus_shipping",
        ),
        Index(
            "ix_orders_user_id",
            "user_id",
        ),
        Index(
            "ix_orders_address_id",
            "address_id",
        ),
        Index(
            "ix_orders_status",
            "status",
        ),
        Index(
            "ix_orders_created_at",
            "created_at",
        ),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    order_number: str = Field(
        sa_column=Column(String(30), nullable=False, unique=True),
    )
    user_id: uuid.UUID = Field(
        sa_column=Column(
            ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
    )
    address_id: Optional[uuid.UUID] = Field(
        default=None,
        sa_column=Column(
            ForeignKey("addresses.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )

    # Delivery snapshot fields — immutable copy of address at checkout
    delivery_full_name: str = Field(
        sa_column=Column(String(150), nullable=False),
    )
    delivery_phone: str = Field(
        sa_column=Column(String(30), nullable=False),
    )
    delivery_address_line: str = Field(
        sa_column=Column(String(500), nullable=False),
    )
    delivery_city: str = Field(
        sa_column=Column(String(100), nullable=False),
    )
    delivery_postal_code: Optional[str] = Field(
        default=None,
        sa_column=Column(String(20), nullable=True),
    )

    # Status and payment
    status: OrderStatus = Field(
        default=OrderStatus.pending,
        sa_column=Column(
            Enum(OrderStatus, name="orderstatus", native_enum=True),
            nullable=False,
            default=OrderStatus.pending,
        ),
    )
    payment_method: PaymentMethod = Field(
        default=PaymentMethod.cod,
        sa_column=Column(
            Enum(PaymentMethod, name="paymentmethod", native_enum=True),
            nullable=False,
            default=PaymentMethod.cod,
        ),
    )
    payment_status: PaymentStatus = Field(
        default=PaymentStatus.pending,
        sa_column=Column(
            Enum(PaymentStatus, name="paymentstatus", native_enum=True),
            nullable=False,
            default=PaymentStatus.pending,
        ),
    )

    # Money fields
    subtotal: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    shipping_fee: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    total: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )

    # Timestamps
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

    # Relationships
    items: list["OrderItem"] = Relationship(back_populates="order")
