"""Admin category endpoints for DeskSpace backend.

Provides CRUD operations for categories.
Requires admin authentication for all endpoints.
"""

import uuid

from fastapi import APIRouter, HTTPException, status

from deskspace_backend.dependencies import CurrentAdminDep, SessionDep
from deskspace_backend.models.category import Category
from deskspace_backend.schemas.category import (
    CategoryAdminResponse,
    CategoryCreate,
    CategoryUpdate,
)
from deskspace_backend.services import category as category_service

router = APIRouter(prefix="/categories", tags=["admin-categories"])


@router.post(
    "",
    response_model=CategoryAdminResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    data: CategoryCreate,
    session: SessionDep,
    admin: CurrentAdminDep,
) -> Category:
    """Create a new category.

    Returns HTTP 409 if a category with the same name already exists.
    """
    try:
        return category_service.create_category(session, data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )


@router.get("", response_model=list[CategoryAdminResponse])
def list_categories(
    session: SessionDep,
    admin: CurrentAdminDep,
) -> list[Category]:
    """Return all categories, including inactive ones."""
    return category_service.list_categories(session, include_inactive=True)


@router.get("/{category_id}", response_model=CategoryAdminResponse)
def get_category(
    category_id: uuid.UUID,
    session: SessionDep,
    admin: CurrentAdminDep,
) -> Category:
    """Retrieve a category by UUID.

    Returns HTTP 404 if the category does not exist.
    """
    category = category_service.get_category_by_id(session, category_id)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    return category


@router.patch("/{category_id}", response_model=CategoryAdminResponse)
def update_category(
    category_id: uuid.UUID,
    data: CategoryUpdate,
    session: SessionDep,
    admin: CurrentAdminDep,
) -> Category:
    """Partially update an existing category.

    Returns HTTP 404 if the category does not exist.
    Returns HTTP 409 if the new name conflicts with another category.
    """
    try:
        category = category_service.update_category(session, category_id, data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    return category


@router.delete("/{category_id}", response_model=CategoryAdminResponse)
def deactivate_category(
    category_id: uuid.UUID,
    session: SessionDep,
    admin: CurrentAdminDep,
) -> Category:
    """Soft-deactivate a category.

    Returns HTTP 404 if the category does not exist.
    """
    category = category_service.deactivate_category(session, category_id)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    return category


@router.patch(
    "/{category_id}/activate",
    response_model=CategoryAdminResponse,
)
def activate_category(
    category_id: uuid.UUID,
    session: SessionDep,
    admin: CurrentAdminDep,
) -> Category:
    """Reactivate a category.

    Returns HTTP 404 if the category does not exist.
    """
    category = category_service.activate_category(session, category_id)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    return category