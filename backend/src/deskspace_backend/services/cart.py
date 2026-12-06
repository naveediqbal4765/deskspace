"""Cart service for DeskSpace backend.

Redis stores active customer carts using one key per customer.
Key format: cart:{user_id}
Data structure: Redis Hash with product_id as field and quantity as value.

PostgreSQL is the source of truth for product information and prices.
Redis only stores product IDs and quantities — never prices or names.
"""

import uuid
from decimal import Decimal

from redis.asyncio import Redis
from sqlmodel import Session, select

from deskspace_backend.models.product import Product
from deskspace_backend.schemas.cart import CartItemResponse, CartResponse


def _cart_key(user_id: uuid.UUID) -> str:
    """Return the Redis key for a customer's cart."""
    return f"cart:{user_id}"


# ---------------------------------------------------------------------------
# Product validation helpers
# ---------------------------------------------------------------------------


def get_product_by_id(
    session: Session,
    product_id: uuid.UUID,
) -> Product | None:
    """Retrieve a product by its UUID.

    Args:
        session: Database session.
        product_id: The UUID of the product.

    Returns:
        The Product object if found, otherwise None.
    """
    statement = select(Product).where(Product.id == product_id)
    return session.exec(statement).first()


def validate_product_for_cart(
    session: Session,
    product_id: uuid.UUID,
    quantity: int,
) -> tuple[Product | None, str | None]:
    """Validate that a product can be added to the cart.

    Checks:
    - Product exists
    - Product is active
    - Requested quantity does not exceed available stock

    Args:
        session: Database session.
        product_id: The UUID of the product to validate.
        quantity: The requested quantity.

    Returns:
        A tuple of (product, error_message).
        If validation passes, error_message is None.
        If validation fails, product is None.
    """
    product = get_product_by_id(session, product_id)

    if product is None:
        return None, "Product not found."

    if not product.is_active:
        return None, "Product is not available."

    if quantity > product.stock_quantity:
        return (
            None,
            f"Insufficient stock. Only {product.stock_quantity} available.",
        )

    return product, None


# ---------------------------------------------------------------------------
# Cart operations
# ---------------------------------------------------------------------------


async def get_cart(
    redis: Redis,
    session: Session,
    user_id: uuid.UUID,
) -> CartResponse:
    """Retrieve the customer's cart with current product information.

    Fetches product IDs and quantities from Redis, then looks up
    current prices and product details from PostgreSQL.

    Args:
        redis: Redis client.
        session: Database session.
        user_id: The UUID of the customer.

    Returns:
        A CartResponse containing all cart items and totals.
    """
    key = _cart_key(user_id)
    cart_data: dict[str, str] = await redis.hgetall(key)

    items: list[CartItemResponse] = []
    total_quantity = 0
    subtotal = Decimal("0.00")

    for product_id_str, quantity_str in cart_data.items():
        product_id = uuid.UUID(product_id_str)
        quantity = int(quantity_str)

        product = get_product_by_id(session, product_id)

        if product is None:
            # Product was deleted — remove from cart
            await redis.hdel(key, product_id_str)
            continue

        unit_price = product.price
        line_total = unit_price * quantity
        in_stock = product.is_active and quantity <= product.stock_quantity

        items.append(
            CartItemResponse(
                product_id=product_id,
                product_name=product.name,
                product_sku=product.sku,
                unit_price=unit_price,
                quantity=quantity,
                line_total=line_total,
                in_stock=in_stock,
            )
        )

        total_quantity += quantity
        subtotal += line_total

    return CartResponse(
        items=items,
        item_count=len(items),
        total_quantity=total_quantity,
        subtotal=subtotal,
    )


async def add_to_cart(
    redis: Redis,
    session: Session,
    user_id: uuid.UUID,
    product_id: uuid.UUID,
    quantity: int,
) -> tuple[CartItemResponse | None, str | None]:
    """Add a product to the cart or increase its quantity.

    If the product already exists in the cart, the quantity is increased.
    Validates product existence, active status, and stock availability.

    Args:
        redis: Redis client.
        session: Database session.
        user_id: The UUID of the customer.
        product_id: The UUID of the product to add.
        quantity: The quantity to add.

    Returns:
        A tuple of (cart_item, error_message).
        If successful, error_message is None.
        If failed, cart_item is None.
    """
    key = _cart_key(user_id)

    # Get current quantity in cart for this product
    current_quantity_str: str | None = await redis.hget(
        key, str(product_id)
    )
    current_quantity = (
        int(current_quantity_str) if current_quantity_str else 0
    )
    new_quantity = current_quantity + quantity

    # Validate product and new total quantity
    product, error = validate_product_for_cart(
        session, product_id, new_quantity
    )
    if error is not None:
        return None, error

    # Update Redis
    await redis.hset(key, str(product_id), str(new_quantity))

    # Build response
    unit_price = product.price
    line_total = unit_price * new_quantity
    in_stock = product.is_active and new_quantity <= product.stock_quantity

    return (
        CartItemResponse(
            product_id=product_id,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=unit_price,
            quantity=new_quantity,
            line_total=line_total,
            in_stock=in_stock,
        ),
        None,
    )


async def update_cart_item(
    redis: Redis,
    session: Session,
    user_id: uuid.UUID,
    product_id: uuid.UUID,
    quantity: int,
) -> tuple[CartItemResponse | None, str | None]:
    """Update the quantity of an item in the cart.

    Sets the quantity to the specified value (replaces, not adds).
    Validates product existence, active status, and stock availability.

    Args:
        redis: Redis client.
        session: Database session.
        user_id: The UUID of the customer.
        product_id: The UUID of the product to update.
        quantity: The new quantity.

    Returns:
        A tuple of (cart_item, error_message).
        If successful, error_message is None.
        If failed, cart_item is None.
    """
    key = _cart_key(user_id)

    # Check if item exists in cart
    exists = await redis.hexists(key, str(product_id))
    if not exists:
        return None, "Product not found in cart."

    # Validate product and quantity
    product, error = validate_product_for_cart(session, product_id, quantity)
    if error is not None:
        return None, error

    # Update Redis
    await redis.hset(key, str(product_id), str(quantity))

    # Build response
    unit_price = product.price
    line_total = unit_price * quantity
    in_stock = product.is_active and quantity <= product.stock_quantity

    return (
        CartItemResponse(
            product_id=product_id,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=unit_price,
            quantity=quantity,
            line_total=line_total,
            in_stock=in_stock,
        ),
        None,
    )


async def remove_cart_item(
    redis: Redis,
    user_id: uuid.UUID,
    product_id: uuid.UUID,
) -> bool:
    """Remove a product from the cart.

    Args:
        redis: Redis client.
        user_id: The UUID of the customer.
        product_id: The UUID of the product to remove.

    Returns:
        True if the item was removed, False if it was not in the cart.
    """
    key = _cart_key(user_id)
    removed = await redis.hdel(key, str(product_id))
    return removed > 0


async def clear_cart(
    redis: Redis,
    user_id: uuid.UUID,
) -> bool:
    """Clear all items from the customer's cart.

    Args:
        redis: Redis client.
        user_id: The UUID of the customer.

    Returns:
        True if the cart was cleared, False if it was already empty.
    """
    key = _cart_key(user_id)
    deleted = await redis.delete(key)
    return deleted > 0