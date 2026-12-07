"""Customer order endpoints for DeskSpace backend.

Provides endpoints for customers to view their own order history
and checkout to create new orders.
Customers can only access their own orders — never another customer's.
"""

import uuid

from fastapi import APIRouter, HTTPException, Request, status

from deskspace_backend.dependencies import CurrentCustomerDep, SessionDep
from deskspace_backend.models.order import Order, OrderStatus
from deskspace_backend.models.product import Product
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


@router.patch("/{order_id}", response_model=OrderResponse)
def update_pending_order(
    order_id: uuid.UUID,
    payload: OrderCreate,
    session: SessionDep,
    user: CurrentCustomerDep,
) -> Order:
    """Update delivery details of a pending order."""
    order = order_service.get_customer_order(session, user.id, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order.status != OrderStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending orders can be edited.",
        )

    order.delivery_full_name = payload.delivery_full_name
    order.delivery_phone = payload.delivery_phone
    order.delivery_address_line = payload.delivery_address_line
    order.delivery_city = payload.delivery_city
    order.delivery_postal_code = payload.delivery_postal_code
    session.add(order)
    session.commit()
    session.refresh(order)
    return order


@router.delete("/{order_id}", response_model=OrderResponse)
def cancel_pending_order(
    order_id: uuid.UUID,
    session: SessionDep,
    user: CurrentCustomerDep,
) -> Order:
    """Cancel a pending order and restore product stock."""
    order = order_service.get_customer_order(session, user.id, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order.status != OrderStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending orders can be cancelled.",
        )

    for item in order.items:
        if item.product_id is not None:
            product = session.get(Product, item.product_id)
            if product is not None:
                product.stock_quantity += item.quantity
                session.add(product)

    order.status = OrderStatus.cancelled
    session.add(order)
    session.commit()
    session.refresh(order)
    return order