"""Order schemas for DeskSpace backend."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from deskspace_backend.models.order import (
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
)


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


class OrderCreate(BaseModel):
    """Schema for creating a new customer order.

    Used by customer endpoints to place orders.
    Only delivery recipient information is accepted from the customer.
    Prices, quantities, totals, order status, and payment status are
    computed server-side from the Redis cart and PostgreSQL data.
    """

    delivery_full_name: str = Field(
        ...,
        min_length=2,
        max_length=150,
        description="Delivery recipient's full name (2-150 characters).",
    )
    delivery_phone: str = Field(
        ...,
        min_length=7,
        max_length=30,
        description="Delivery recipient's phone number (7-30 characters).",
    )
    delivery_address_line: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Delivery street address (5-500 characters).",
    )
    delivery_city: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Delivery city (2-100 characters).",
    )
    delivery_postal_code: str | None = Field(
        default=None,
        max_length=20,
        description="Optional delivery postal code (up to 20 characters).",
    )

    @field_validator("delivery_full_name", mode="before")
    @classmethod
    def strip_delivery_full_name(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank full names."""
        return _strip_and_reject_blank(value, "Delivery full name")

    @field_validator("delivery_phone", mode="before")
    @classmethod
    def strip_delivery_phone(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank phone numbers."""
        return _strip_and_reject_blank(value, "Delivery phone")

    @field_validator("delivery_address_line", mode="before")
    @classmethod
    def strip_delivery_address_line(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank address lines."""
        return _strip_and_reject_blank(value, "Delivery address line")

    @field_validator("delivery_city", mode="before")
    @classmethod
    def strip_delivery_city(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank city names."""
        return _strip_and_reject_blank(value, "Delivery city")


class OrderItemResponse(BaseModel):
    """Response schema for OrderItem data.

    Includes the historical snapshot fields stored at the time of order.
    These values remain even if the product's details change later.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID | None
    product_name: str
    product_sku: str
    unit_price: Decimal
    quantity: int
    total_price: Decimal


class OrderResponse(BaseModel):
    """Customer response schema for Order data.

    Includes the order details and its items.
    Does not expose other customers' information or internal admin fields.
    Field aliases map delivery_* model fields to simpler response names.
    """

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: uuid.UUID
    order_number: str
    full_name: str = Field(validation_alias="delivery_full_name")
    phone: str = Field(validation_alias="delivery_phone")
    address_line: str = Field(validation_alias="delivery_address_line")
    city: str = Field(validation_alias="delivery_city")
    postal_code: str | None = Field(validation_alias="delivery_postal_code")
    status: OrderStatus
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    subtotal: Decimal
    shipping_fee: Decimal
    total: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]


class OrderAdminResponse(BaseModel):
    """Admin response schema for Order data.

    Includes all order fields needed by the admin dashboard,
    including customer ID and payment information.
    Field aliases map delivery_* model fields to simpler response names.
    """

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: uuid.UUID
    order_number: str
    user_id: uuid.UUID
    address_id: uuid.UUID | None
    full_name: str = Field(validation_alias="delivery_full_name")
    phone: str = Field(validation_alias="delivery_phone")
    address_line: str = Field(validation_alias="delivery_address_line")
    city: str = Field(validation_alias="delivery_city")
    postal_code: str | None = Field(validation_alias="delivery_postal_code")
    status: OrderStatus
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    subtotal: Decimal
    shipping_fee: Decimal
    total: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]


class OrderStatusUpdate(BaseModel):
    """Schema for updating an order's status.

    Used by admin endpoints to change order status.
    """

    status: OrderStatus = Field(
        ...,
        description="The new order status.",
    )
