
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
    image_path: str | None = Field(
        default=None,
        max_length=500,
        description="Optional category image path.",
    )


class CategoryUpdate(BaseModel):
    """Schema for partially updating an existing category.

    Only name, description, and image_path may be modified.
    Fields slug, id, is_active, and timestamps are managed server-side.

    name may be omitted for partial updates, but explicitly setting it
    to null is rejected (HTTP 422).
    description and image_path may be set to null to clear them.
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
    image_path: str | None = Field(
        default=None,
        max_length=500,
        description="Optional category image path.",
    )

    @field_validator("name", mode="before")
    @classmethod
    def name_must_not_be_null(cls, v: str | None) -> str | None:
        """Reject explicit null values for name."""
        if v is None:
            raise ValueError("Category name must not be null.")
        return v


class CategoryResponse(BaseModel):
    """Public response schema for Category data."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    image_path: str | None


class CategoryAdminResponse(BaseModel):
    """Admin response schema for Category data."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    image_path: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
