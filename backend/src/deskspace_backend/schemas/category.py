"""Category schemas for DeskSpace backend."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryCreate(BaseModel):
    """Schema for creating a new category.

    Used by admin endpoints to create categories.
    The slug is auto-generated from the name server-side.
    """

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Category name (2-100 characters).",
    )
    description: str | None = Field(
        default=None,
        description="Optional category description.",
    )


class CategoryUpdate(BaseModel):
    """Schema for partially updating an existing category.

    Only `name` and `description` may be modified.
    Fields `slug`, `id`, `is_active`, and timestamps are managed server-side
    and must not be supplied by clients.

    `name` may be omitted for partial updates, but explicitly setting it
    to `null` is rejected (HTTP 422). Use a non-null string to rename.
    `description` may be set to `null` to clear it.
    """

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
        description="Category name (2-100 characters).",
    )
    description: str | None = Field(
        default=None,
        description="Optional category description.",
    )

    @field_validator("name", mode="before")
    @classmethod
    def name_must_not_be_null(cls, v: str | None) -> str | None:
        """Reject explicit null values for name."""
        if v is None:
            raise ValueError("Category name must not be null.")
        return v


class CategoryResponse(BaseModel):
    """Public response schema for Category data.

    Serializes SQLModel Category objects for public API responses.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None


class CategoryAdminResponse(BaseModel):
    """Admin response schema for Category data.

    Includes all public fields plus internal metadata
    (is_active, created_at, updated_at) for admin dashboards.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime