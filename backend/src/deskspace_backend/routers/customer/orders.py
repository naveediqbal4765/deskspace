"""Customer order endpoints for DeskSpace backend.

Provides endpoints for customers to view their own order history
and checkout to create new orders.
Customers can only access their own orders — never another customer's.
"""

import uuid

from fastapi import APIRouter, HTTPException, Request, status

from deskspace_backend.dependencies import CurrentCustomerDep, SessionDep
from deskspace_backend.models.order import Order
from deskspace_backend.schemas.order import OrderCreate, OrderResponse
from deskspace_backend.services import order as order_service
from deskspace_backend.services.checkout import checkout

router = APIRouter(prefix="/orders", tags=["customer-orders"])


@router.get("", response_model=list[OrderResponse])
def list_my_orders(
    session: SessionDep,
    user: CurrentCustomerDep,
) -> list[Order]:
    """Return the authenticated customer's order history.

    Orders are returned in descending order by creation date (newest first).
    Only orders belonging to the authenticated customer are returned.
    """
    return order_service.list_customer_orders(session, user.id)


@router.get("/{order_id}", response_model=OrderResponse)
def get_my_order(
    order_id: uuid.UUID,
    session: SessionDep,
    user: CurrentCustomerDep,
) -> Order:
    """Retrieve a single order belonging to the authenticated customer.

    Returns HTTP 404 if the order does not exist or belongs to another user.
    """
    order = order_service.get_customer_order(session, user.id, order_id)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found.",
        )

    return order


@router.post(
    "/checkout",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def checkout_order(
    order_data: OrderCreate,
    request: Request,
    session: SessionDep,
    user: CurrentCustomerDep,
) -> Order:
    """Create a new order from the customer's Redis cart.

    Validates products against PostgreSQL, calculates totals,
    creates the order with order items, reduces stock, and clears
    the cart only after successful database commit.

    Returns HTTP 400 if:
    - Cart is empty
    - A product is not found, inactive, or has insufficient stock
    - An error occurs during order processing
    """
    redis = request.app.state.redis
    order, error = await checkout(redis, session, user.id, order_data)

    if error is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    # order is guaranteed to be non-None when error is None
    return order  # type: ignore[return-value]
