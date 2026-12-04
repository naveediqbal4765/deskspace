"""Public product endpoints for DeskSpace backend."""

from fastapi import APIRouter, HTTPException, status

from deskspace_backend.dependencies import SessionDep
from deskspace_backend.models.product import Product
from deskspace_backend.schemas.product import ProductResponse
from deskspace_backend.services import product as product_service

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=list[ProductResponse])
def list_products(session: SessionDep) -> list[Product]:
    """Return all active products."""
    return product_service.list_products(session, include_inactive=False)


@router.get("/category/{category_slug}", response_model=list[ProductResponse])
def list_products_by_category(
    category_slug: str,
    session: SessionDep,
) -> list[Product]:
    """Return active products belonging to an active category.

    Returns an empty list if the category does not exist or is inactive.
    """
    return product_service.list_products_by_category(session, category_slug)


@router.get("/{slug}", response_model=ProductResponse)
def get_product_by_slug(
    slug: str,
    session: SessionDep,
) -> Product:
    """Return one active product by slug.

    Returns HTTP 404 if no active product matches the slug.
    """
    product = product_service.get_product_by_slug(session, slug)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return product