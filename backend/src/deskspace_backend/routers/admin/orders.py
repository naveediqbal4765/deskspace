"""Admin order endpoints for DeskSpace backend.

Provides endpoints for admins to view all orders and update order status.
"""

import uuid

from fastapi import APIRouter, HTTPException, status

from deskspace_backend.dependencies import CurrentAdminDep, SessionDep
from deskspace_backend.models.order import Order
from deskspace_backend.schemas.order import OrderAdminResponse, OrderStatusUpdate
from deskspace_backend.services import order as order_service

router = APIRouter(prefix="/orders", tags=["admin-orders"])


@router.get("", response_model=list[OrderAdminResponse])
def list_all_orders(
    session: SessionDep,
    admin: CurrentAdminDep,
) -> list[Order]:
    """Return all orders in the system.

    Orders are returned in descending order by creation date (newest first).
    Requires admin authentication.
    """
    return order_service.list_all_orders(session)


@router.get("/{order_id}", response_model=OrderAdminResponse)
def get_order(
    order_id: uuid.UUID,
    session: SessionDep,
    admin: CurrentAdminDep,
) -> Order:
    """Retrieve a single order by its UUID.

    Returns HTTP 404 if the order does not exist.
    Requires admin authentication.
    """
    order = order_service.get_order_by_id(session, order_id)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found.",
        )

    return order


@router.patch("/{order_id}/status", response_model=OrderAdminResponse)
def update_order_status(
    order_id: uuid.UUID,
    data: OrderStatusUpdate,
    session: SessionDep,
    admin: CurrentAdminDep,
) -> Order:
    """Update the status of an existing order.

    Returns HTTP 404 if the order does not exist.
    Requires admin authentication.
    """
    order = order_service.update_order_status(session, order_id, data.status)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found.",
        )

    return order