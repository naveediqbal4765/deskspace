"""Order service for DeskSpace backend.

Encapsulates all order business logic: retrieval, listing,
and status updates.
"""

import uuid

from sqlmodel import Session, select

from deskspace_backend.models.order import Order, OrderStatus
from deskspace_backend.models.order_item import OrderItem


# ---------------------------------------------------------------------------
# Customer order operations
# ---------------------------------------------------------------------------


def list_customer_orders(
    session: Session,
    user_id: uuid.UUID,
) -> list[Order]:
    """Return all orders belonging to a specific customer.

    Orders are returned in descending order by creation date (newest first).
    Only orders owned by the specified user_id are returned.

    Args:
        session: Database session.
        user_id: The UUID of the customer whose orders to retrieve.

    Returns:
        A list of Order objects belonging to the customer.
    """
    statement = (
        select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
    )
    return list(session.exec(statement).all())


def get_customer_order(
    session: Session,
    user_id: uuid.UUID,
    order_id: uuid.UUID,
) -> Order | None:
    """Retrieve a single order belonging to a specific customer.

    Returns the order only if it belongs to the specified user.
    Returns None if the order does not exist or belongs to another user.

    Args:
        session: Database session.
        user_id: The UUID of the customer.
        order_id: The UUID of the order to retrieve.

    Returns:
        The Order object if found and owned by the user, otherwise None.
    """
    statement = select(Order).where(
        Order.id == order_id,
        Order.user_id == user_id,
    )
    return session.exec(statement).first()


def get_order_items(
    session: Session,
    order_id: uuid.UUID,
) -> list[OrderItem]:
    """Retrieve all order items for a specific order.

    Args:
        session: Database session.
        order_id: The UUID of the order.

    Returns:
        A list of OrderItem objects for the order.
    """
    statement = select(OrderItem).where(OrderItem.order_id == order_id)
    return list(session.exec(statement).all())


# ---------------------------------------------------------------------------
# Admin order operations
# ---------------------------------------------------------------------------


def list_all_orders(session: Session) -> list[Order]:
    """Return all orders in the system.

    Orders are returned in descending order by creation date (newest first).

    Args:
        session: Database session.

    Returns:
        A list of all Order objects.
    """
    statement = select(Order).order_by(Order.created_at.desc())
    return list(session.exec(statement).all())


def get_order_by_id(
    session: Session,
    order_id: uuid.UUID,
) -> Order | None:
    """Retrieve an order by its UUID.

    This function does not check ownership — it is intended for admin use.

    Args:
        session: Database session.
        order_id: The UUID of the order to retrieve.

    Returns:
        The Order object if found, otherwise None.
    """
    statement = select(Order).where(Order.id == order_id)
    return session.exec(statement).first()


def update_order_status(
    session: Session,
    order_id: uuid.UUID,
    new_status: OrderStatus,
) -> Order | None:
    """Update the status of an existing order.

    Args:
        session: Database session.
        order_id: The UUID of the order to update.
        new_status: The new OrderStatus value.

    Returns:
        The updated Order object if found, otherwise None.
    """
    order = get_order_by_id(session, order_id)

    if order is None:
        return None

    order.status = new_status

    try:
        session.add(order)
        session.commit()
        session.refresh(order)
    except Exception:
        session.rollback()
        raise

    return order