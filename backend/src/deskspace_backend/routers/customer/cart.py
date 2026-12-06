"""Customer cart endpoints for DeskSpace backend.

Provides endpoints for customers to manage their shopping cart.
Cart data is stored in Redis; product information is fetched from PostgreSQL.
"""

import uuid

from fastapi import APIRouter, HTTPException, Request, status

from deskspace_backend.dependencies import CurrentCustomerDep, SessionDep
from deskspace_backend.schemas.cart import (
    CartItemAdd,
    CartItemResponse,
    CartItemUpdate,
    CartResponse,
)
from deskspace_backend.services import cart as cart_service

router = APIRouter(prefix="/cart", tags=["customer-cart"])


@router.get("", response_model=CartResponse)
async def get_my_cart(
    request: Request,
    session: SessionDep,
    user: CurrentCustomerDep,
) -> CartResponse:
    """Return the authenticated customer's cart.

    Fetches product IDs and quantities from Redis, then looks up
    current prices and product details from PostgreSQL.
    Returns an empty cart if no items have been added.
    """
    redis = request.app.state.redis
    return await cart_service.get_cart(redis, session, user.id)


@router.post(
    "/items",
    response_model=CartItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_item(
    item: CartItemAdd,
    request: Request,
    session: SessionDep,
    user: CurrentCustomerDep,
) -> CartItemResponse:
    """Add a product to the cart or increase its quantity.

    If the product already exists in the cart, the quantity is increased.
    Returns HTTP 400 if the product is not found, inactive, or if
    the requested quantity exceeds available stock.
    """
    redis = request.app.state.redis
    cart_item, error = await cart_service.add_to_cart(
        redis, session, user.id, item.product_id, item.quantity
    )

    if error is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    return cart_item


@router.patch("/items/{product_id}", response_model=CartItemResponse)
async def update_item(
    product_id: uuid.UUID,
    item: CartItemUpdate,
    request: Request,
    session: SessionDep,
    user: CurrentCustomerDep,
) -> CartItemResponse:
    """Update the quantity of an item in the cart.

    Sets the quantity to the specified value (replaces, not adds).
    Returns HTTP 404 if the product is not in the cart.
    Returns HTTP 400 if the product is not found, inactive, or if
    the requested quantity exceeds available stock.
    """
    redis = request.app.state.redis
    cart_item, error = await cart_service.update_cart_item(
        redis, session, user.id, product_id, item.quantity
    )

    if error is not None:
        if error == "Product not found in cart.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    return cart_item


@router.delete(
    "/items/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_item(
    product_id: uuid.UUID,
    request: Request,
    user: CurrentCustomerDep,
) -> None:
    """Remove a product from the cart.

    Returns HTTP 404 if the product is not in the cart.
    """
    redis = request.app.state.redis
    removed = await cart_service.remove_cart_item(redis, user.id, product_id)

    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found in cart.",
        )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_my_cart(
    request: Request,
    user: CurrentCustomerDep,
) -> None:
    """Clear all items from the customer's cart.

    Returns HTTP 404 if the cart is already empty.
    """
    redis = request.app.state.redis
    cleared = await cart_service.clear_cart(redis, user.id)

    if not cleared:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart is already empty.",
        )