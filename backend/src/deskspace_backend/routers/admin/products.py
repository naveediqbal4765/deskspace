"""Admin product endpoints for DeskSpace backend.

NOTE: This router is NOT registered in api.py because admin authorization
has not been implemented yet. Once an admin auth dependency is available,
uncomment the registration in api.py and add the dependency to each endpoint.
"""

import uuid

from fastapi import APIRouter, HTTPException, status

from deskspace_backend.dependencies import SessionDep
from deskspace_backend.models.product import Product
from deskspace_backend.schemas.product import (
    ProductAdminResponse,
    ProductCreate,
    ProductUpdate,
)
from deskspace_backend.services import product as product_service

router = APIRouter(prefix="/products", tags=["admin-products"])


@router.post(
    "",
    response_model=ProductAdminResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    data: ProductCreate,
    session: SessionDep,
) -> Product:
    """Create a new product.

    Returns HTTP 409 if a product with the same SKU already exists or
    the referenced category does not exist or is inactive.
    """
    try:
        return product_service.create_product(session, data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )


@router.get("", response_model=list[ProductAdminResponse])
def list_products(session: SessionDep) -> list[Product]:
    """Return all products, including inactive ones."""
    return product_service.list_products(session, include_inactive=True)


@router.get("/{product_id}", response_model=ProductAdminResponse)
def get_product(product_id: uuid.UUID, session: SessionDep) -> Product:
    """Retrieve a product by UUID.

    Returns HTTP 404 if the product does not exist.
    """
    product = product_service.get_product_by_id(session, product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return product


@router.patch("/{product_id}", response_model=ProductAdminResponse)
def update_product(
    product_id: uuid.UUID,
    data: ProductUpdate,
    session: SessionDep,
) -> Product:
    """Partially update an existing product.

    Returns HTTP 404 if the product does not exist.
    Returns HTTP 409 if the new SKU conflicts with another product or
    the new category does not exist or is inactive.
    """
    try:
        product = product_service.update_product(session, product_id, data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return product


@router.delete(
    "/{product_id}",
    response_model=ProductAdminResponse,
    status_code=status.HTTP_200_OK,
)
def deactivate_product(
    product_id: uuid.UUID,
    session: SessionDep,
) -> Product:
    """Soft-deactivate a product.

    Returns HTTP 404 if the product does not exist.
    """
    product = product_service.deactivate_product(session, product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return product


@router.patch(
    "/{product_id}/activate",
    response_model=ProductAdminResponse,
)
def activate_product(
    product_id: uuid.UUID,
    session: SessionDep,
) -> Product:
    """Reactivate a product.

    Returns HTTP 404 if the product does not exist.
    """
    product = product_service.activate_product(session, product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return product