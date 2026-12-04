
"""Product schemas for DeskSpace backend."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


class ProductCreate(BaseModel):
    """Schema for creating a new product.

    Used by admin endpoints to create products.
    The slug is auto-generated from the name server-side.
    Generated fields (id, slug, timestamps, is_active) are not accepted.
    """

    name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Product name (1-200 characters).",
    )
    sku: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description=(
            "Stock Keeping Unit identifier (1-50 characters). "
            "Must be unique."
        ),
    )
    description: str | None = Field(
        default=None,
        description="Optional product description.",
    )
    price: Decimal = Field(
        ...,
        gt=0,
        max_digits=10,
        decimal_places=2,
        description=(
            "Product price. Must be a positive decimal "
            "(up to 10 digits, 2 decimal places)."
        ),
    )
    stock_quantity: int = Field(
        ...,
        ge=0,
        description="Available stock quantity. Must be a non-negative integer.",
    )
    image_path: str | None = Field(
        default=None,
        max_length=500,
        description="Optional path to the product image.",
    )
    category_id: uuid.UUID = Field(
        ...,
        description="UUID of the category this product belongs to.",
    )

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank product names."""
        return _strip_and_reject_blank(value, "Product name")

    @field_validator("sku", mode="before")
    @classmethod
    def strip_sku(cls, value: str | None) -> str:
        """Strip whitespace and reject null or blank SKUs."""
        return _strip_and_reject_blank(value, "Product SKU")


class ProductUpdate(BaseModel):
    """Schema for partially updating an existing product.

    Only mutable fields may be supplied. Fields id, slug, and timestamps
    are managed server-side and must not be supplied by clients.

    Required fields may be omitted for partial updates, but explicitly
    setting them to null is rejected. Nullable fields can be cleared.
    """

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="Product name (1-200 characters).",
    )
    sku: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description=(
            "Stock Keeping Unit identifier (1-50 characters). "
            "Must be unique."
        ),
    )
    description: str | None = Field(
        default=None,
        description="Optional product description. Set to null to clear.",
    )
    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2,
        description="Product price. Must be positive if provided.",
    )
    stock_quantity: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Available stock quantity. "
            "Must be non-negative if provided."
        ),
    )
    image_path: str | None = Field(
        default=None,
        max_length=500,
        description="Optional path to the product image. Set to null to clear.",
    )
    category_id: uuid.UUID | None = Field(
        default=None,
        description="UUID of the category this product belongs to.",
    )

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: str | None) -> str:
        """Reject null, strip whitespace, and reject blank product names."""
        return _strip_and_reject_blank(value, "Product name")

    @field_validator("sku", mode="before")
    @classmethod
    def validate_sku(cls, value: str | None) -> str:
        """Reject null, strip whitespace, and reject blank SKUs."""
        return _strip_and_reject_blank(value, "Product SKU")

    @field_validator("price", mode="before")
    @classmethod
    def price_must_not_be_null(cls, value: Decimal | None) -> Decimal:
        """Reject explicit null values for price."""
        if value is None:
            raise ValueError("Product price must not be null.")
        return value

    @field_validator("stock_quantity", mode="before")
    @classmethod
    def stock_quantity_must_not_be_null(cls, value: int | None) -> int:
        """Reject explicit null values for stock quantity."""
        if value is None:
            raise ValueError("Product stock quantity must not be null.")
        return value

    @field_validator("category_id", mode="before")
    @classmethod
    def category_id_must_not_be_null(
        cls,
        value: uuid.UUID | None,
    ) -> uuid.UUID:
        """Reject explicit null values for category ID."""
        if value is None:
            raise ValueError("Product category ID must not be null.")
        return value


class ProductResponse(BaseModel):
    """Public response schema for Product data."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    price: Decimal
    image_path: str | None
    category_id: uuid.UUID


class ProductAdminResponse(BaseModel):
    """Admin response schema for Product data.

    Includes all public fields plus internal administrative fields.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    sku: str
    description: str | None
    price: Decimal
    stock_quantity: int
    image_path: str | None
    category_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
