"""Tests for DeskSpace checkout functionality.

Tests cover:
- Checkout service operations (with mocked Redis and database)
- Successful checkout flow
- Empty cart rejection
- Insufficient stock rejection
- Inactive/unavailable product rejection
- Shipping fee calculation
- Stock reduction
- Redis cart clearing after successful commit
- Transaction rollback on failure
"""

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from deskspace_backend.models.order import OrderStatus, PaymentMethod, PaymentStatus
from deskspace_backend.schemas.order import OrderCreate


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_redis():
    """Create a mock Redis client."""
    redis = AsyncMock()
    redis.hgetall = AsyncMock(return_value={})
    redis.delete = AsyncMock(return_value=1)
    return redis


@pytest.fixture
def mock_session():
    """Create a mock database session."""
    session = MagicMock()
    session.commit = MagicMock()
    session.rollback = MagicMock()
    session.add = MagicMock()
    session.refresh = MagicMock()
    return session


@pytest.fixture
def sample_product():
    """Create a sample active product with sufficient stock."""
    product = MagicMock()
    product.id = uuid.uuid4()
    product.name = "Test Notebook"
    product.sku = "NOTE-001"
    product.price = Decimal("250.00")
    product.is_active = True
    product.stock_quantity = 50
    return product


@pytest.fixture
def sample_product_expensive():
    """Create a sample expensive product (for free shipping test)."""
    product = MagicMock()
    product.id = uuid.uuid4()
    product.name = "Premium Desk Organizer"
    product.sku = "ORG-001"
    product.price = Decimal("2500.00")
    product.is_active = True
    product.stock_quantity = 20
    return product


@pytest.fixture
def inactive_product():
    """Create a sample inactive product."""
    product = MagicMock()
    product.id = uuid.uuid4()
    product.name = "Discontinued Item"
    product.sku = "DISC-001"
    product.price = Decimal("100.00")
    product.is_active = False
    product.stock_quantity = 10
    return product


@pytest.fixture
def low_stock_product():
    """Create a product with low stock."""
    product = MagicMock()
    product.id = uuid.uuid4()
    product.name = "Limited Edition Pen"
    product.sku = "PEN-LTD"
    product.price = Decimal("500.00")
    product.is_active = True
    product.stock_quantity = 2
    return product


@pytest.fixture
def order_create_data():
    """Create sample order delivery information."""
    return OrderCreate(
        delivery_full_name="Ahmed Khan",
        delivery_phone="03001234567",
        delivery_address_line="123 Main Street, Gulberg",
        delivery_city="Lahore",
        delivery_postal_code="54000",
    )


# ---------------------------------------------------------------------------
# Shipping fee calculation tests
# ---------------------------------------------------------------------------


class TestShippingFeeCalculation:
    """Tests for shipping fee calculation logic."""

    def test_shipping_fee_below_threshold(self):
        """Orders below Rs. 5,000 should have Rs. 200 shipping."""
        from deskspace_backend.services.checkout import calculate_shipping_fee

        subtotal = Decimal("4999.00")
        fee = calculate_shipping_fee(subtotal)
        assert fee == Decimal("200.00")

    def test_shipping_fee_at_threshold(self):
        """Orders at exactly Rs. 5,000 should have free shipping."""
        from deskspace_backend.services.checkout import calculate_shipping_fee

        subtotal = Decimal("5000.00")
        fee = calculate_shipping_fee(subtotal)
        assert fee == Decimal("0.00")

    def test_shipping_fee_above_threshold(self):
        """Orders above Rs. 5,000 should have free shipping."""
        from deskspace_backend.services.checkout import calculate_shipping_fee

        subtotal = Decimal("10000.00")
        fee = calculate_shipping_fee(subtotal)
        assert fee == Decimal("0.00")

    def test_shipping_fee_zero_subtotal(self):
        """Zero subtotal should have Rs. 200 shipping (edge case)."""
        from deskspace_backend.services.checkout import calculate_shipping_fee

        subtotal = Decimal("0.00")
        fee = calculate_shipping_fee(subtotal)
        assert fee == Decimal("200.00")


# ---------------------------------------------------------------------------
# Checkout service tests
# ---------------------------------------------------------------------------


class TestCheckoutService:
    """Tests for checkout service functions."""

    @pytest.mark.anyio
    async def test_checkout_empty_cart_rejected(
        self, mock_redis, mock_session, order_create_data
    ):
        """Checkout should fail when cart is empty."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {}  # Empty cart

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert error == "Cart is empty."
        mock_session.commit.assert_not_called()

    @pytest.mark.anyio
    async def test_checkout_product_not_found(
        self, mock_redis, mock_session, order_create_data
    ):
        """Checkout should fail when a product in cart no longer exists."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(product_id): "2"}

        # Product not found in database
        mock_session.exec.return_value.first.return_value = None

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert "not found" in error.lower()
        mock_session.commit.assert_not_called()

    @pytest.mark.anyio
    async def test_checkout_inactive_product_rejected(
        self, mock_redis, mock_session, inactive_product, order_create_data
    ):
        """Checkout should fail when a product is inactive."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(inactive_product.id): "1"}

        mock_session.exec.return_value.first.return_value = inactive_product

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert "not available" in error.lower()
        mock_session.commit.assert_not_called()

    @pytest.mark.anyio
    async def test_checkout_insufficient_stock_rejected(
        self, mock_redis, mock_session, low_stock_product, order_create_data
    ):
        """Checkout should fail when requested quantity exceeds stock."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        # Request 5 but only 2 available
        mock_redis.hgetall.return_value = {str(low_stock_product.id): "5"}

        mock_session.exec.return_value.first.return_value = low_stock_product

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert "insufficient stock" in error.lower()
        mock_session.commit.assert_not_called()

    @pytest.mark.anyio
    async def test_successful_checkout_with_shipping(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Successful checkout should create order, reduce stock, clear cart."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        quantity = 3
        mock_redis.hgetall.return_value = {str(sample_product.id): str(quantity)}

        mock_session.exec.return_value.first.return_value = sample_product

        # Mock order number allocation
        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000001",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        assert error is None
        assert order is not None
        assert order.order_number == "DS-2026-000001"
        assert order.user_id == user_id
        assert order.status == OrderStatus.pending
        assert order.payment_method == PaymentMethod.cod
        assert order.payment_status == PaymentStatus.pending

        # Verify subtotal: 250.00 * 3 = 750.00
        expected_subtotal = sample_product.price * quantity
        assert order.subtotal == expected_subtotal

        # Verify shipping: subtotal < 5000, so shipping = 200
        assert order.shipping_fee == Decimal("200.00")

        # Verify total
        assert order.total == expected_subtotal + Decimal("200.00")

        # Verify stock was reduced
        assert sample_product.stock_quantity == 50 - quantity

        # Verify session operations
        mock_session.add.assert_called()
        mock_session.commit.assert_called_once()

        # Verify Redis cart was cleared
        mock_redis.delete.assert_called_once()

    @pytest.mark.anyio
    async def test_successful_checkout_free_shipping(
        self, mock_redis, mock_session, sample_product_expensive, order_create_data
    ):
        """Orders >= Rs. 5,000 should get free shipping."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        quantity = 2  # 2500 * 2 = 5000 (exactly at threshold)
        mock_redis.hgetall.return_value = {
            str(sample_product_expensive.id): str(quantity)
        }

        mock_session.exec.return_value.first.return_value = sample_product_expensive

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000002",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        assert error is None
        assert order is not None

        # Verify subtotal: 2500 * 2 = 5000
        expected_subtotal = sample_product_expensive.price * quantity
        assert order.subtotal == expected_subtotal

        # Verify free shipping
        assert order.shipping_fee == Decimal("0.00")

        # Verify total equals subtotal
        assert order.total == expected_subtotal

    @pytest.mark.anyio
    async def test_checkout_multiple_items(
        self,
        mock_redis,
        mock_session,
        sample_product,
        sample_product_expensive,
        order_create_data,
    ):
        """Checkout with multiple items should calculate totals correctly."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {
            str(sample_product.id): "2",  # 250 * 2 = 500
            str(sample_product_expensive.id): "2",  # 2500 * 2 = 5000
        }

        # Return different products based on query
        def mock_exec(statement):
            mock_result = MagicMock()
            # Extract product_id from statement (simplified mock)
            if hasattr(statement, "where"):
                # Return appropriate product based on context
                if sample_product.id in str(statement):
                    mock_result.first.return_value = sample_product
                else:
                    mock_result.first.return_value = sample_product_expensive
            return mock_result

        # Use a simpler approach - return products in order
        products = [sample_product, sample_product_expensive]
        call_count = [0]

        def get_product(*args, **kwargs):
            result = MagicMock()
            if call_count[0] < len(products):
                result.first.return_value = products[call_count[0]]
                call_count[0] += 1
            else:
                result.first.return_value = None
            return result

        mock_session.exec.side_effect = get_product

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000003",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        assert error is None
        assert order is not None

        # Total: 500 + 5000 = 5500 (free shipping)
        expected_subtotal = Decimal("5500.00")
        assert order.subtotal == expected_subtotal
        assert order.shipping_fee == Decimal("0.00")
        assert order.total == expected_subtotal

    @pytest.mark.anyio
    async def test_checkout_preserves_product_snapshot(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Order items should store product name, SKU, and price at checkout time."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(sample_product.id): "1"}
        mock_session.exec.return_value.first.return_value = sample_product

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000004",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        assert error is None
        assert order is not None

        # Verify order items were added with snapshot data
        # The session.add should have been called with Order and OrderItems
        added_objects = [call.args[0] for call in mock_session.add.call_args_list]

        # Find OrderItem objects
        order_items = [
            obj for obj in added_objects if hasattr(obj, "product_name")
        ]

        assert len(order_items) >= 1
        item = order_items[0]
        assert item.product_name == sample_product.name
        assert item.product_sku == sample_product.sku
        assert item.unit_price == sample_product.price

    @pytest.mark.anyio
    async def test_checkout_database_failure_rolls_back(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Database failure should trigger rollback and preserve cart."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(sample_product.id): "1"}
        mock_session.exec.return_value.first.return_value = sample_product

        # Simulate database commit failure
        mock_session.commit.side_effect = Exception("Database error")

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000005",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        assert order is None
        assert "error" in error.lower()

        # Verify rollback was called
        mock_session.rollback.assert_called_once()

        # Verify cart was NOT cleared (preserved for retry)
        mock_redis.delete.assert_not_called()

    @pytest.mark.anyio
    async def test_checkout_reduces_stock(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Checkout should reduce product stock quantity."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        initial_stock = sample_product.stock_quantity
        quantity = 5
        mock_redis.hgetall.return_value = {str(sample_product.id): str(quantity)}
        mock_session.exec.return_value.first.return_value = sample_product

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000006",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        assert error is None
        assert sample_product.stock_quantity == initial_stock - quantity

    @pytest.mark.anyio
    async def test_checkout_clears_cart_only_after_commit(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Redis cart should only be cleared after successful database commit."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(sample_product.id): "1"}
        mock_session.exec.return_value.first.return_value = sample_product

        call_order = []

        def track_commit():
            call_order.append("commit")

        def track_delete(*args, **kwargs):
            call_order.append("delete")

        mock_session.commit.side_effect = track_commit
        mock_redis.delete.side_effect = track_delete

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000007",
        ):
            await checkout(mock_redis, mock_session, user_id, order_create_data)

        # Verify commit happened before delete
        assert call_order == ["commit", "delete"]


# ---------------------------------------------------------------------------
# Order create schema validation tests
# ---------------------------------------------------------------------------


class TestOrderCreateSchema:
    """Tests for OrderCreate schema validation."""

    def test_valid_order_create(self):
        """Valid delivery information should pass validation."""
        data = OrderCreate(
            delivery_full_name="Test User",
            delivery_phone="03001234567",
            delivery_address_line="123 Test Street",
            delivery_city="Karachi",
            delivery_postal_code="75000",
        )
        assert data.delivery_full_name == "Test User"
        assert data.delivery_phone == "03001234567"

    def test_blank_full_name_rejected(self):
        """Blank delivery full name should be rejected."""
        with pytest.raises(ValueError):
            OrderCreate(
                delivery_full_name="   ",
                delivery_phone="03001234567",
                delivery_address_line="123 Test Street",
                delivery_city="Karachi",
            )

    def test_blank_phone_rejected(self):
        """Blank delivery phone should be rejected."""
        with pytest.raises(ValueError):
            OrderCreate(
                delivery_full_name="Test User",
                delivery_phone="   ",
                delivery_address_line="123 Test Street",
                delivery_city="Karachi",
            )

    def test_short_phone_rejected(self):
        """Phone number shorter than 7 characters should be rejected."""
        with pytest.raises(ValueError):
            OrderCreate(
                delivery_full_name="Test User",
                delivery_phone="123",
                delivery_address_line="123 Test Street",
                delivery_city="Karachi",
            )

    def test_optional_postal_code(self):
        """Postal code should be optional."""
        data = OrderCreate(
            delivery_full_name="Test User",
            delivery_phone="03001234567",
            delivery_address_line="123 Test Street",
            delivery_city="Karachi",
        )
        assert data.delivery_postal_code is None


# ---------------------------------------------------------------------------
# Cart data validation tests
# ---------------------------------------------------------------------------


class TestCartDataValidation:
    """Tests for cart data validation during checkout."""

    @pytest.mark.anyio
    async def test_checkout_invalid_product_uuid(
        self, mock_redis, mock_session, order_create_data
    ):
        """Checkout should fail gracefully with invalid product UUID in cart."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {"not-a-valid-uuid": "2"}

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert "invalid product identifier" in error.lower()
        mock_session.commit.assert_not_called()

    @pytest.mark.anyio
    async def test_checkout_invalid_quantity_non_integer(
        self, mock_redis, mock_session, order_create_data
    ):
        """Checkout should fail gracefully with non-integer quantity in cart."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(product_id): "not-a-number"}

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert "invalid quantity" in error.lower()
        mock_session.commit.assert_not_called()

    @pytest.mark.anyio
    async def test_checkout_invalid_quantity_zero(
        self, mock_redis, mock_session, order_create_data
    ):
        """Checkout should reject zero quantity in cart."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(product_id): "0"}

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert "invalid quantity" in error.lower()
        mock_session.commit.assert_not_called()

    @pytest.mark.anyio
    async def test_checkout_invalid_quantity_negative(
        self, mock_redis, mock_session, order_create_data
    ):
        """Checkout should reject negative quantity in cart."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(product_id): "-5"}

        order, error = await checkout(
            mock_redis, mock_session, user_id, order_create_data
        )

        assert order is None
        assert "invalid quantity" in error.lower()
        mock_session.commit.assert_not_called()


# ---------------------------------------------------------------------------
# Post-commit error handling tests
# ---------------------------------------------------------------------------


class TestPostCommitErrorHandling:
    """Tests for error handling after successful database commit."""

    @pytest.mark.anyio
    async def test_checkout_redis_delete_failure_returns_order(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Redis deletion failure should not affect order creation success."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(sample_product.id): "1"}
        mock_session.exec.return_value.first.return_value = sample_product

        # Simulate Redis delete failure
        mock_redis.delete.side_effect = Exception("Redis connection error")

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000008",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        # Order should still be returned successfully
        assert error is None
        assert order is not None
        assert order.order_number == "DS-2026-000008"

        # Verify commit was called (order was created)
        mock_session.commit.assert_called_once()

    @pytest.mark.anyio
    async def test_checkout_refresh_failure_returns_order(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Refresh failure after commit should not affect order creation success."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(sample_product.id): "1"}
        mock_session.exec.return_value.first.return_value = sample_product

        # Simulate refresh failure
        mock_session.refresh.side_effect = Exception("Database error")

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000009",
        ):
            order, error = await checkout(
                mock_redis, mock_session, user_id, order_create_data
            )

        # Order should still be returned successfully
        assert error is None
        assert order is not None
        assert order.order_number == "DS-2026-000009"

        # Verify commit was called
        mock_session.commit.assert_called_once()

        # Verify Redis cart was still cleared
        mock_redis.delete.assert_called_once()


# ---------------------------------------------------------------------------
# Row-level lock tests
# ---------------------------------------------------------------------------


class TestRowLevelLocking:
    """Tests for SELECT FOR UPDATE row-level locking."""

    @pytest.mark.anyio
    async def test_checkout_uses_select_for_update(
        self, mock_redis, mock_session, sample_product, order_create_data
    ):
        """Checkout should use SELECT FOR UPDATE when fetching products."""
        from deskspace_backend.services.checkout import checkout

        user_id = uuid.uuid4()
        mock_redis.hgetall.return_value = {str(sample_product.id): "1"}

        # Track the statement used
        statements_used = []

        def track_exec(statement):
            statements_used.append(statement)
            result = MagicMock()
            result.first.return_value = sample_product
            return result

        mock_session.exec.side_effect = track_exec

        with patch(
            "deskspace_backend.services.checkout.allocate_order_number",
            return_value="DS-2026-000010",
        ):
            await checkout(mock_redis, mock_session, user_id, order_create_data)

        # Verify at least one statement was executed
        assert len(statements_used) >= 1

        # Verify the statement includes FOR UPDATE
        statement_str = str(statements_used[0])
        assert "for update" in statement_str.lower()
