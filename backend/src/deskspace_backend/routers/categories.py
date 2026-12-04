"""Public category endpoints for DeskSpace backend."""

from fastapi import APIRouter, HTTPException, status

from deskspace_backend.dependencies import SessionDep
from deskspace_backend.models.category import Category
from deskspace_backend.schemas.category import CategoryResponse
from deskspace_backend.services import category as category_service

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryResponse])
def list_categories(session: SessionDep) -> list[Category]:
    """Return all active categories."""
    return category_service.list_categories(session, include_inactive=False)


@router.get("/{slug}", response_model=CategoryResponse)
def get_category_by_slug(
    slug: str,
    session: SessionDep,
) -> Category:
    """Return one active category by slug.

    Returns HTTP 404 if no active category matches the slug.
    """
    category = category_service.get_category_by_slug(session, slug)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    return category