"""Cart schemas for DeskSpace backend.

Redis stores only product IDs and quantities.
Product information and prices are fetched from PostgreSQL on retrieval.
"""

import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class CartItemAdd(BaseModel):
    """Schema for adding a product to the cart.

    Accepts a product ID and quantity.
    If the product already exists in the cart, the quantity is increased.
    """

    product_id: uuid.UUID = Field(
        ...,
        description="The UUID of the product to add.",
    )
    quantity: int = Field(
        ...,
        gt=0,
        description="Quantity to add (must be a positive integer).",
    )


class CartItemUpdate(BaseModel):
    """Schema for updating a cart item's quantity.

    Used by the PATCH endpoint to set a new quantity.
    """

    quantity: int = Field(
        ...,
        gt=0,
        description="New quantity (must be a positive integer).",
    )


class CartItemResponse(BaseModel):
    """Response schema for a single cart item.

    Includes product information fetched from PostgreSQL.
    Prices are current prices from the database, not stored in Redis.
    """

    product_id: uuid.UUID
    product_name: str
    product_sku: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal = Field(
        description="Total price for this line (unit_price × quantity).",
    )
    in_stock: bool = Field(
        description="Whether the product is active and has sufficient stock.",
    )


class CartResponse(BaseModel):
    """Response schema for the full cart.

    Contains all cart items and computed totals.
    All prices are fetched fresh from PostgreSQL.
    """

    items: list[CartItemResponse]
    item_count: int = Field(
        description="Total number of distinct items in the cart.",
    )
    total_quantity: int = Field(
        description="Sum of all item quantities.",
    )
    subtotal: Decimal = Field(
        description="Sum of all line totals.",
    )