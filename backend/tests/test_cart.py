
"""Tests for DeskSpace cart functionality.

Tests cover:
- Cart schemas validation
- Cart service operations (with mocked Redis)
- Cart router endpoints (with mocked Redis and database)
"""

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from deskspace_backend.schemas.cart import (
    CartItemAdd,
    CartItemResponse,
    CartItemUpdate,
    CartResponse,
)


# ---------------------------------------------------------------------------
# Cart schema tests
# ---------------------------------------------------------------------------


class TestCartItemAdd:
    """Tests for CartItemAdd schema."""

    def test_valid_cart_item_add(self):
        product_id = uuid.uuid4()
        item = CartItemAdd(product_id=product_id, quantity=2)

        assert item.product_id == product_id
        assert item.quantity == 2

    def test_cart_item_add_quantity_must_be_positive(self):
        with pytest.raises(ValueError):
            CartItemAdd(product_id=uuid.uuid4(), quantity=0)

    def test_cart_item_add_quantity_cannot_be_negative(self):
        with pytest.raises(ValueError):
            CartItemAdd(product_id=uuid.uuid4(), quantity=-1)


class TestCartItemUpdate:
    """Tests for CartItemUpdate schema."""

    def test_valid_cart_item_update(self):
        item = CartItemUpdate(quantity=5)
        assert item.quantity == 5

    def test_cart_item_update_quantity_must_be_positive(self):
        with pytest.raises(ValueError):
            CartItemUpdate(quantity=0)

    def test_cart_item_update_quantity_cannot_be_negative(self):
        with pytest.raises(ValueError):
            CartItemUpdate(quantity=-1)


class TestCartItemResponse:
    """Tests for CartItemResponse schema."""

    def test_valid_cart_item_response(self):
        product_id = uuid.uuid4()
        item = CartItemResponse(
            product_id=product_id,
            product_name="Test Product",
            product_sku="TEST-001",
            unit_price=Decimal("25.00"),
            quantity=2,
            line_total=Decimal("50.00"),
            in_stock=True,
        )

        assert item.product_id == product_id
        assert item.product_name == "Test Product"
        assert item.product_sku == "TEST-001"
        assert item.unit_price == Decimal("25.00")
        assert item.quantity == 2
        assert item.line_total == Decimal("50.00")
        assert item.in_stock is True

    def test_cart_item_response_out_of_stock(self):
        item = CartItemResponse(
            product_id=uuid.uuid4(),
            product_name="Out of Stock Product",
            product_sku="OOS-001",
            unit_price=Decimal("10.00"),
            quantity=5,
            line_total=Decimal("50.00"),
            in_stock=False,
        )

        assert item.in_stock is False


class TestCartResponse:
    """Tests for CartResponse schema."""

    def test_empty_cart_response(self):
        cart = CartResponse(
            items=[],
            item_count=0,
            total_quantity=0,
            subtotal=Decimal("0.00"),
        )

        assert cart.items == []
        assert cart.item_count == 0
        assert cart.total_quantity == 0
        assert cart.subtotal == Decimal("0.00")

    def test_cart_response_with_items(self):
        item1 = CartItemResponse(
            product_id=uuid.uuid4(),
            product_name="Product 1",
            product_sku="P1-001",
            unit_price=Decimal("10.00"),
            quantity=2,
            line_total=Decimal("20.00"),
            in_stock=True,
        )
        item2 = CartItemResponse(
            product_id=uuid.uuid4(),
            product_name="Product 2",
            product_sku="P2-001",
            unit_price=Decimal("15.00"),
            quantity=1,
            line_total=Decimal("15.00"),
            in_stock=True,
        )

        cart = CartResponse(
            items=[item1, item2],
            item_count=2,
            total_quantity=3,
            subtotal=Decimal("35.00"),
        )

        assert len(cart.items) == 2
        assert cart.item_count == 2
        assert cart.total_quantity == 3
        assert cart.subtotal == Decimal("35.00")


# ---------------------------------------------------------------------------
# Cart service tests (with mocked Redis)
# ---------------------------------------------------------------------------


class TestCartService:
    """Tests for cart service functions."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis client."""
        redis = AsyncMock()
        redis.hgetall = AsyncMock(return_value={})
        redis.hget = AsyncMock(return_value=None)
        redis.hset = AsyncMock()
        redis.hdel = AsyncMock(return_value=1)
        redis.hexists = AsyncMock(return_value=True)
        redis.delete = AsyncMock(return_value=1)
        return redis

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return MagicMock()

    @pytest.fixture
    def sample_product(self):
        """Create a sample product for testing."""
        product = MagicMock()
        product.id = uuid.uuid4()
        product.name = "Test Product"
        product.sku = "TEST-001"
        product.price = Decimal("25.00")
        product.is_active = True
        product.stock_quantity = 10
        return product

    @pytest.mark.anyio
    async def test_get_empty_cart(self, mock_redis, mock_session):
        """Test retrieving an empty cart."""
        from deskspace_backend.services.cart import get_cart

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {}

        result = await get_cart(mock_redis, mock_session, user_id)

        assert result.items == []
        assert result.item_count == 0
        assert result.total_quantity == 0
        assert result.subtotal == Decimal("0.00")

    @pytest.mark.anyio
    async def test_add_to_cart_new_item(
        self, mock_redis, mock_session, sample_product
    ):
        """Test adding a new item to the cart."""
        from deskspace_backend.services.cart import add_to_cart

        user_id = uuid.uuid4()
        mock_redis.hget.return_value = None

        with patch(
            "deskspace_backend.services.cart.get_product_by_id",
            return_value=sample_product,
        ):
            item, error = await add_to_cart(
                mock_redis, mock_session, user_id, sample_product.id, 2
            )

        assert error is None
        assert item is not None
        assert item.product_id == sample_product.id
        assert item.quantity == 2
        assert item.line_total == Decimal("50.00")
        mock_redis.hset.assert_called_once()

    @pytest.mark.anyio
    async def test_add_to_cart_existing_item(
        self, mock_redis, mock_session, sample_product
    ):
        """Test adding to an existing item in the cart."""
        from deskspace_backend.services.cart import add_to_cart

        user_id = uuid.uuid4()
        mock_redis.hget.return_value = "3"

        with patch(
            "deskspace_backend.services.cart.get_product_by_id",
            return_value=sample_product,
        ):
            item, error = await add_to_cart(
                mock_redis, mock_session, user_id, sample_product.id, 2
            )

        assert error is None
        assert item is not None
        assert item.quantity == 5
        assert item.line_total == Decimal("125.00")

    @pytest.mark.anyio
    async def test_add_to_cart_product_not_found(
        self, mock_redis, mock_session
    ):
        """Test adding a non-existent product to the cart."""
        from deskspace_backend.services.cart import add_to_cart

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hget.return_value = None

        with patch(
            "deskspace_backend.services.cart.get_product_by_id",
            return_value=None,
        ):
            item, error = await add_to_cart(
                mock_redis, mock_session, user_id, product_id, 1
            )

        assert item is None
        assert error == "Product not found."

    @pytest.mark.anyio
    async def test_add_to_cart_insufficient_stock(
        self, mock_redis, mock_session, sample_product
    ):
        """Test adding more than available stock."""
        from deskspace_backend.services.cart import add_to_cart

        user_id = uuid.uuid4()
        sample_product.stock_quantity = 5
        mock_redis.hget.return_value = "3"

        with patch(
            "deskspace_backend.services.cart.get_product_by_id",
            return_value=sample_product,
        ):
            item, error = await add_to_cart(
                mock_redis, mock_session, user_id, sample_product.id, 5
            )

        assert item is None
        assert "Insufficient stock" in error

    @pytest.mark.anyio
    async def test_add_to_cart_inactive_product(
        self, mock_redis, mock_session, sample_product
    ):
        """Test adding an inactive product to the cart."""
        from deskspace_backend.services.cart import add_to_cart

        user_id = uuid.uuid4()
        sample_product.is_active = False
        mock_redis.hget.return_value = None

        with patch(
            "deskspace_backend.services.cart.get_product_by_id",
            return_value=sample_product,
        ):
            item, error = await add_to_cart(
                mock_redis, mock_session, user_id, sample_product.id, 1
            )

        assert item is None
        assert error == "Product is not available."

    @pytest.mark.anyio
    async def test_update_cart_item(
        self, mock_redis, mock_session, sample_product
    ):
        """Test updating an item's quantity."""
        from deskspace_backend.services.cart import update_cart_item

        user_id = uuid.uuid4()
        mock_redis.hexists.return_value = True

        with patch(
            "deskspace_backend.services.cart.get_product_by_id",
            return_value=sample_product,
        ):
            item, error = await update_cart_item(
                mock_redis, mock_session, user_id, sample_product.id, 5
            )

        assert error is None
        assert item is not None
        assert item.quantity == 5
        assert item.line_total == Decimal("125.00")

    @pytest.mark.anyio
    async def test_update_cart_item_not_in_cart(
        self, mock_redis, mock_session
    ):
        """Test updating an item that's not in the cart."""
        from deskspace_backend.services.cart import update_cart_item

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hexists.return_value = False

        item, error = await update_cart_item(
            mock_redis, mock_session, user_id, product_id, 5
        )

        assert item is None
        assert error == "Product not found in cart."

    @pytest.mark.anyio
    async def test_remove_cart_item(self, mock_redis):
        """Test removing an item from the cart."""
        from deskspace_backend.services.cart import remove_cart_item

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hdel.return_value = 1

        result = await remove_cart_item(mock_redis, user_id, product_id)

        assert result is True
        mock_redis.hdel.assert_called_once()

    @pytest.mark.anyio
    async def test_remove_cart_item_not_found(self, mock_redis):
        """Test removing an item that's not in the cart."""
        from deskspace_backend.services.cart import remove_cart_item

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hdel.return_value = 0

        result = await remove_cart_item(mock_redis, user_id, product_id)

        assert result is False

    @pytest.mark.anyio
    async def test_clear_cart(self, mock_redis):
        """Test clearing the entire cart."""
        from deskspace_backend.services.cart import clear_cart

        user_id = uuid.uuid4()
        mock_redis.delete.return_value = 1

        result = await clear_cart(mock_redis, user_id)

        assert result is True
        mock_redis.delete.assert_called_once()

    @pytest.mark.anyio
    async def test_clear_empty_cart(self, mock_redis):
        """Test clearing an already empty cart."""
        from deskspace_backend.services.cart import clear_cart

        user_id = uuid.uuid4()
        mock_redis.delete.return_value = 0

        result = await clear_cart(mock_redis, user_id)

        assert result is False


# ---------------------------------------------------------------------------
# Cart key format tests
# ---------------------------------------------------------------------------


class TestCartKey:
    """Tests for Redis key format."""

    def test_cart_key_format(self):
        from deskspace_backend.services.cart import _cart_key

        user_id = uuid.uuid4()
        key = _cart_key(user_id)

        assert key == f"cart:{user_id}"
        assert key.startswith("cart:")