"""Checkout service for DeskSpace backend.

Handles the complete checkout flow:
1. Read cart from Redis
2. Validate cart data (UUIDs, quantities)
3. Validate products from PostgreSQL (never trust Redis prices/stock)
4. Calculate subtotal, shipping, and total
5. Create order and order items
6. Reduce product stock (with row-level lock)
7. Commit transaction
8. Clear Redis cart only after successful commit

Shipping rules:
- Subtotal below Rs. 5,000: Rs. 200 shipping fee
- Subtotal Rs. 5,000 or above: free shipping
"""

import logging
import uuid
from decimal import Decimal

from redis.asyncio import Redis
from sqlmodel import Session, select

from deskspace_backend.models.order import (
    Order,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
)
from deskspace_backend.models.order_item import OrderItem
from deskspace_backend.models.product import Product
from deskspace_backend.schemas.order import OrderCreate
from deskspace_backend.services.order_sequence import allocate_order_number


logger = logging.getLogger(__name__)

# Shipping threshold and fee constants
SHIPPING_FREE_THRESHOLD = Decimal("5000.00")
SHIPPING_FEE = Decimal("200.00")


def calculate_shipping_fee(subtotal: Decimal) -> Decimal:
    """Calculate shipping fee based on order subtotal.

    Args:
        subtotal: The order subtotal (before shipping).

    Returns:
        The shipping fee: Rs. 200 if subtotal < Rs. 5,000, otherwise Rs. 0.
    """
    if subtotal >= SHIPPING_FREE_THRESHOLD:
        return Decimal("0.00")
    return SHIPPING_FEE


def _cart_key(user_id: uuid.UUID) -> str:
    """Return the Redis key for a customer's cart."""
    return f"cart:{user_id}"


async def checkout(
    redis: Redis,
    session: Session,
    user_id: uuid.UUID,
    order_data: OrderCreate,
) -> tuple[Order | None, str | None]:
    """Process a customer checkout.

    Reads the cart from Redis, validates products against PostgreSQL,
    calculates totals, creates the order, reduces stock, and clears
    the cart only after successful database commit.

    Args:
        redis: Redis client.
        session: Database session.
        user_id: The UUID of the customer.
        order_data: Delivery information from the customer.

    Returns:
        A tuple of (order, error_message).
        If successful, error_message is None.
        If failed, order is None.
    """
    # Step 1: Read cart from Redis
    key = _cart_key(user_id)
    cart_data: dict[str, str] = await redis.hgetall(key)

    if not cart_data:
        return None, "Cart is empty."

    # Step 2: Validate cart data (UUIDs and quantities)
    parsed_items: list[tuple[uuid.UUID, int]] = []

    for product_id_str, quantity_str in cart_data.items():
        # Validate product UUID
        try:
            product_id = uuid.UUID(product_id_str)
        except (ValueError, AttributeError):
            return None, f"Invalid product identifier in cart: {product_id_str}."

        # Validate quantity
        try:
            quantity = int(quantity_str)
        except (ValueError, TypeError):
            return None, f"Invalid quantity in cart for product {product_id_str}."

        if quantity <= 0:
            return None, f"Invalid quantity in cart for product {product_id_str}."

        parsed_items.append((product_id, quantity))

    # Step 3: Fetch products with row-level lock and validate
    items_to_create: list[tuple[Product, int]] = []
    subtotal = Decimal("0.00")

    for product_id, quantity in parsed_items:
        # Use SELECT FOR UPDATE to lock the row for concurrent access
        statement = (
            select(Product)
            .where(Product.id == product_id)
            .with_for_update()
        )
        product = session.exec(statement).first()

        if product is None:
            return None, f"Product not found: {product_id}."

        if not product.is_active:
            return None, f"Product '{product.name}' is not available."

        if quantity > product.stock_quantity:
            return (
                None,
                f"Insufficient stock for '{product.name}'. "
                f"Only {product.stock_quantity} available.",
            )

        items_to_create.append((product, quantity))
        subtotal += product.price * quantity

    # Step 4: Calculate shipping and total
    shipping_fee = calculate_shipping_fee(subtotal)
    total = subtotal + shipping_fee

    # Step 5: Allocate order number
    try:
        order_number = allocate_order_number(session.get_bind())
    except (ValueError, RuntimeError) as e:
        return None, f"Failed to allocate order number: {e}"

    # Step 6: Create order
    order = Order(
        order_number=order_number,
        user_id=user_id,
        delivery_full_name=order_data.delivery_full_name,
        delivery_phone=order_data.delivery_phone,
        delivery_address_line=order_data.delivery_address_line,
        delivery_city=order_data.delivery_city,
        delivery_postal_code=order_data.delivery_postal_code,
        status=OrderStatus.pending,
        payment_method=PaymentMethod.cod,
        payment_status=PaymentStatus.pending,
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        total=total,
    )

    session.add(order)

    # Step 7: Create order items and reduce stock
    for product, quantity in items_to_create:
        order_item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=product.price,
            quantity=quantity,
            total_price=product.price * quantity,
        )
        session.add(order_item)

        # Reduce stock (product is already locked with FOR UPDATE)
        product.stock_quantity -= quantity
        session.add(product)

    # Step 8: Commit transaction
    try:
        session.commit()
    except Exception:
        session.rollback()
        return None, "An error occurred while processing your order."

    # Step 9: Refresh order after successful commit
    # This is a post-commit operation; failure here does not affect order creation
    try:
        session.refresh(order)
    except Exception:
        logger.warning(
            "Failed to refresh order %s after commit. Order was created successfully.",
            order.id,
        )

    # Step 10: Clear Redis cart only after successful commit
    # Redis failure does not affect the order - it was already created
    try:
        await redis.delete(key)
    except Exception:
        logger.warning(
            "Failed to clear Redis cart for user %s after successful checkout. "
            "Order %s was created successfully. Cart should be cleared manually.",
            user_id,
            order.order_number,
        )

    return order, None
