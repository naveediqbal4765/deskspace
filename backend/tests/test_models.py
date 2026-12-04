"""PostgreSQL tests for DeskSpace database models."""

import time
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import Enum, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, SQLModel, select

from deskspace_backend.core.config import settings
from deskspace_backend.models import (
    Address,
    AuthSession,
    Category,
    Order,
    OrderItem,
    OrderSequence,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    Product,
    StoreSetting,
    User,
    UserRole,
)
from deskspace_backend.services.order_sequence import allocate_order_number


@pytest.fixture(scope="session")
def engine():
    """Create an isolated PostgreSQL schema for this test session."""

    database_url = settings.database_url

    if not database_url.startswith(("postgresql://", "postgresql+")):
        pytest.fail("Model tests require a PostgreSQL database.")

    schema_name = f"test_models_{uuid.uuid4().hex}"

    admin_engine = create_engine(database_url, pool_pre_ping=True)
    test_engine = None
    schema_created = False

    try:
        with admin_engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema_name}"'))
        schema_created = True

        test_engine = create_engine(
            database_url,
            connect_args={"options": f"-c search_path={schema_name}"},
            pool_pre_ping=True,
        )

        SQLModel.metadata.create_all(test_engine)

        yield test_engine

    finally:
        if test_engine is not None:
            test_engine.dispose()

        if schema_created:
            with admin_engine.begin() as connection:
                connection.execute(
                    text(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
                )

        admin_engine.dispose()


@pytest.fixture
def session(engine):
    """Provide a fresh database session for each test."""

    with Session(engine) as database_session:
        yield database_session


# ---------------------------------------------------------------------------
# UserRole tests
# ---------------------------------------------------------------------------


def test_user_role_values():
    assert UserRole.customer.value == "customer"
    assert UserRole.admin.value == "admin"


def test_user_role_has_exactly_two_members():
    assert len(UserRole) == 2


def test_invalid_user_role_raises_value_error():
    with pytest.raises(ValueError):
        UserRole("superuser")


# ---------------------------------------------------------------------------
# User model tests
# ---------------------------------------------------------------------------


def test_user_creation(session):
    user = User(
        email="customer@example.com",
        password_hash="hashed_password",
        first_name="John",
        last_name="Doe",
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    assert isinstance(user.id, uuid.UUID)
    assert user.email == "customer@example.com"
    assert user.first_name == "John"
    assert user.last_name == "Doe"


def test_user_default_role_is_customer(session):
    user = User(
        email="default-role@example.com",
        password_hash="hashed_password",
        first_name="Jane",
        last_name="Doe",
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    assert user.role == UserRole.customer


def test_user_can_have_admin_role(session):
    user = User(
        email="admin@example.com",
        password_hash="hashed_password",
        first_name="Admin",
        last_name="User",
        role=UserRole.admin,
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    assert user.role == UserRole.admin


def test_user_default_is_active_is_true(session):
    user = User(
        email="active@example.com",
        password_hash="hashed_password",
        first_name="Active",
        last_name="User",
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    assert user.is_active is True


def test_user_can_be_deactivated(session):
    user = User(
        email="inactive@example.com",
        password_hash="hashed_password",
        first_name="Inactive",
        last_name="User",
        is_active=False,
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    assert user.is_active is False


def test_user_email_must_be_lowercase(session):
    user = User(
        email="UPPERCASE@example.com",
        password_hash="hashed_password",
        first_name="Upper",
        last_name="Case",
    )

    session.add(user)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_user_email_must_be_unique(session):
    email = "duplicate@example.com"

    first_user = User(
        email=email,
        password_hash="hashed_password",
        first_name="First",
        last_name="User",
    )

    second_user = User(
        email=email,
        password_hash="another_hash",
        first_name="Second",
        last_name="User",
    )

    session.add(first_user)
    session.commit()

    session.add(second_user)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_user_timestamps_are_timezone_aware(session):
    user = User(
        email="timestamps@example.com",
        password_hash="hashed_password",
        first_name="Time",
        last_name="Stamp",
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    assert isinstance(user.created_at, datetime)
    assert isinstance(user.updated_at, datetime)

    assert user.created_at.tzinfo is not None
    assert user.updated_at.tzinfo is not None

    assert user.created_at.utcoffset() is not None
    assert user.updated_at.utcoffset() is not None


def test_user_updated_at_changes_on_update(session):
    user = User(
        email="update-time@example.com",
        password_hash="hashed_password",
        first_name="Before",
        last_name="Update",
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    original_updated_at = user.updated_at

    time.sleep(0.01)

    user.first_name = "After"
    session.add(user)
    session.commit()
    session.refresh(user)

    assert user.updated_at > original_updated_at


def test_user_table_name():
    assert User.__tablename__ == "users"


def test_user_required_columns_are_not_nullable(engine):
    columns = inspect(engine).get_columns("users")

    required_columns = {
        "email",
        "password_hash",
        "first_name",
        "last_name",
        "role",
        "is_active",
        "created_at",
        "updated_at",
    }

    column_map = {column["name"]: column for column in columns}

    for column_name in required_columns:
        assert column_map[column_name]["nullable"] is False


def test_user_email_check_constraint_exists(engine):
    constraints = inspect(engine).get_check_constraints("users")

    constraint_names = {constraint["name"] for constraint in constraints}

    assert "ck_users_email_lowercase" in constraint_names


def test_user_functional_unique_email_index_exists(engine):
    result = (
        engine.connect()
        .execute(
            text(
                """
            SELECT indexdef
            FROM pg_indexes
            WHERE schemaname = current_schema()
              AND tablename = 'users'
              AND indexname = 'uq_users_email_lower'
            """
            )
        )
        .scalar_one_or_none()
    )

    assert result is not None
    assert "UNIQUE INDEX" in result.upper()
    assert "LOWER(" in result.upper()
    assert "EMAIL" in result.upper()


def test_user_role_uses_postgresql_enum(engine):
    role_type = User.__table__.c.role.type

    assert isinstance(role_type, Enum)
    assert role_type.native_enum is True

    result = (
        engine.connect()
        .execute(
            text(
                """
            SELECT e.enumlabel
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_type t ON t.oid = a.atttypid
            JOIN pg_enum e ON e.enumtypid = t.oid
            WHERE n.nspname = current_schema()
              AND c.relname = 'users'
              AND a.attname = 'role'
            ORDER BY e.enumsortorder
            """
            )
        )
        .scalars()
        .all()
    )

    assert result == ["customer", "admin"]


# ---------------------------------------------------------------------------
# Category model tests
# ---------------------------------------------------------------------------


def test_category_creation(session):
    category = Category(
        name="Notebooks",
        slug="notebooks",
        description="Notebooks and journals",
    )

    session.add(category)
    session.commit()
    session.refresh(category)

    assert isinstance(category.id, uuid.UUID)
    assert category.name == "Notebooks"
    assert category.slug == "notebooks"
    assert category.description == "Notebooks and journals"


def test_category_description_is_optional(session):
    category = Category(
        name="Writing Supplies",
        slug="writing-supplies",
    )

    session.add(category)
    session.commit()
    session.refresh(category)

    assert category.description is None


def test_category_default_is_active_is_true(session):
    category = Category(
        name="Desk Accessories",
        slug="desk-accessories",
    )

    session.add(category)
    session.commit()
    session.refresh(category)

    assert category.is_active is True


def test_category_can_be_deactivated(session):
    category = Category(
        name="Office Essentials",
        slug="office-essentials",
        is_active=False,
    )

    session.add(category)
    session.commit()
    session.refresh(category)

    assert category.is_active is False


def test_category_name_must_be_unique(session):
    first_category = Category(
        name="Unique Category",
        slug="unique-category-one",
    )

    second_category = Category(
        name="Unique Category",
        slug="unique-category-two",
    )

    session.add(first_category)
    session.commit()

    session.add(second_category)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_category_slug_must_be_unique(session):
    first_category = Category(
        name="First Category",
        slug="shared-slug",
    )

    second_category = Category(
        name="Second Category",
        slug="shared-slug",
    )

    session.add(first_category)
    session.commit()

    session.add(second_category)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_category_timestamps_are_timezone_aware(session):
    category = Category(
        name="Timestamp Category",
        slug="timestamp-category",
    )

    session.add(category)
    session.commit()
    session.refresh(category)

    assert isinstance(category.created_at, datetime)
    assert isinstance(category.updated_at, datetime)

    assert category.created_at.tzinfo is not None
    assert category.updated_at.tzinfo is not None

    assert category.created_at.utcoffset() is not None
    assert category.updated_at.utcoffset() is not None


def test_category_updated_at_changes_on_update(session):
    category = Category(
        name="Before Update",
        slug="before-update",
    )

    session.add(category)
    session.commit()
    session.refresh(category)

    original_updated_at = category.updated_at

    time.sleep(0.01)

    category.name = "After Update"
    session.add(category)
    session.commit()
    session.refresh(category)

    assert category.updated_at > original_updated_at


def test_category_table_name():
    assert Category.__tablename__ == "categories"


def test_category_required_columns_are_not_nullable(engine):
    columns = inspect(engine).get_columns("categories")

    required_columns = {
        "name",
        "slug",
        "is_active",
        "created_at",
        "updated_at",
    }

    column_map = {column["name"]: column for column in columns}

    for column_name in required_columns:
        assert column_map[column_name]["nullable"] is False


def test_category_name_and_slug_have_unique_constraints(engine):
    constraints = inspect(engine).get_unique_constraints("categories")

    unique_columns = {
        tuple(constraint["column_names"]) for constraint in constraints
    }

    assert ("name",) in unique_columns
    assert ("slug",) in unique_columns


def test_category_has_no_parent_or_hierarchy_column(engine):
    columns = inspect(engine).get_columns("categories")
    column_names = {column["name"] for column in columns}

    assert "parent_id" not in column_names


# ---------------------------------------------------------------------------
# Product model tests
# ---------------------------------------------------------------------------


def _create_category(session, name=None, slug=None):
    """Helper to create a category for product tests."""
    if name is None:
        name = f"Test Category {uuid.uuid4().hex}"
    if slug is None:
        slug = f"test-category-{uuid.uuid4().hex}"
    category = Category(name=name, slug=slug)
    session.add(category)
    session.commit()
    session.refresh(category)
    return category


def test_product_creation(session):
    category = _create_category(session)

    product = Product(
        name="Ergonomic Keyboard",
        slug="ergonomic-keyboard",
        sku="KB-ERG-001",
        price=Decimal("79.99"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert isinstance(product.id, uuid.UUID)
    assert product.name == "Ergonomic Keyboard"
    assert product.slug == "ergonomic-keyboard"
    assert product.sku == "KB-ERG-001"
    assert product.price == Decimal("79.99")
    assert product.category_id == category.id


def test_product_defaults(session):
    category = _create_category(
        session, name="Defaults Cat", slug="defaults-cat"
    )

    product = Product(
        name="Default Product",
        slug="default-product",
        sku="DEF-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.stock_quantity == 0
    assert product.is_active is True
    assert product.description is None
    assert product.image_path is None


def test_product_price_is_decimal(session):
    category = _create_category(session, name="Decimal Cat", slug="decimal-cat")

    product = Product(
        name="Decimal Price Product",
        slug="decimal-price-product",
        sku="DEC-001",
        price=Decimal("123.45"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert isinstance(product.price, Decimal)
    assert product.price == Decimal("123.45")


def test_product_price_precision(session):
    category = _create_category(
        session, name="Precision Cat", slug="precision-cat"
    )

    product = Product(
        name="Precision Price Product",
        slug="precision-price-product",
        sku="PREC-001",
        price=Decimal("99999999.99"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.price == Decimal("99999999.99")


def test_product_category_foreign_key(session):
    category = _create_category(session, name="FK Cat", slug="fk-cat")

    product = Product(
        name="FK Product",
        slug="fk-product",
        sku="FK-001",
        price=Decimal("25.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.category_id == category.id


def test_product_category_id_is_required(session):
    product = Product(
        name="No Category Product",
        slug="no-category-product",
        sku="NOCAT-001",
        price=Decimal("15.00"),
        category_id=None,
    )

    session.add(product)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_product_sku_must_be_unique(session):
    category = _create_category(session, name="SKU Cat", slug="sku-cat")

    first_product = Product(
        name="First SKU Product",
        slug="first-sku-product",
        sku="UNIQUE-SKU",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    second_product = Product(
        name="Second SKU Product",
        slug="second-sku-product",
        sku="UNIQUE-SKU",
        price=Decimal("20.00"),
        category_id=category.id,
    )

    session.add(first_product)
    session.commit()

    session.add(second_product)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_product_slug_must_be_unique(session):
    category = _create_category(session, name="Slug Cat", slug="slug-cat")

    first_product = Product(
        name="First Slug Product",
        slug="shared-slug",
        sku="SLUG-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    second_product = Product(
        name="Second Slug Product",
        slug="shared-slug",
        sku="SLUG-002",
        price=Decimal("20.00"),
        category_id=category.id,
    )

    session.add(first_product)
    session.commit()

    session.add(second_product)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_product_price_must_be_positive(session):
    category = _create_category(session, name="Price Cat", slug="price-cat")

    product = Product(
        name="Zero Price Product",
        slug="zero-price-product",
        sku="ZERO-001",
        price=Decimal("0"),
        category_id=category.id,
    )

    session.add(product)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_product_price_cannot_be_negative(session):
    category = _create_category(
        session, name="Neg Price Cat", slug="neg-price-cat"
    )

    product = Product(
        name="Negative Price Product",
        slug="negative-price-product",
        sku="NEG-001",
        price=Decimal("-5.00"),
        category_id=category.id,
    )

    session.add(product)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_product_stock_quantity_cannot_be_negative(session):
    category = _create_category(session, name="Stock Cat", slug="stock-cat")

    product = Product(
        name="Negative Stock Product",
        slug="negative-stock-product",
        sku="NEGSTOCK-001",
        price=Decimal("10.00"),
        stock_quantity=-1,
        category_id=category.id,
    )

    session.add(product)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_product_stock_quantity_can_be_zero(session):
    category = _create_category(
        session, name="Zero Stock Cat", slug="zero-stock-cat"
    )

    product = Product(
        name="Zero Stock Product",
        slug="zero-stock-product",
        sku="ZEROSTOCK-001",
        price=Decimal("10.00"),
        stock_quantity=0,
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.stock_quantity == 0


def test_product_description_is_nullable(session):
    category = _create_category(session, name="Desc Cat", slug="desc-cat")

    product = Product(
        name="No Description Product",
        slug="no-description-product",
        sku="NODESC-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.description is None


def test_product_description_can_be_set(session):
    category = _create_category(session, name="DescSet Cat", slug="descset-cat")

    product = Product(
        name="Described Product",
        slug="described-product",
        sku="DESC-001",
        price=Decimal("10.00"),
        description="A high-quality ergonomic keyboard.",
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.description == "A high-quality ergonomic keyboard."


def test_product_image_path_is_nullable(session):
    category = _create_category(session, name="Img Cat", slug="img-cat")

    product = Product(
        name="No Image Product",
        slug="no-image-product",
        sku="NOIMG-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.image_path is None


def test_product_image_path_can_be_set(session):
    category = _create_category(session, name="ImgSet Cat", slug="imgset-cat")

    product = Product(
        name="Image Product",
        slug="image-product",
        sku="IMG-001",
        price=Decimal("10.00"),
        image_path="/images/products/keyboard.jpg",
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.image_path == "/images/products/keyboard.jpg"


def test_product_default_is_active_is_true(session):
    category = _create_category(session, name="Active Cat", slug="active-cat")

    product = Product(
        name="Active Product",
        slug="active-product",
        sku="ACT-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.is_active is True


def test_product_can_be_deactivated(session):
    category = _create_category(
        session, name="Inactive Cat", slug="inactive-cat"
    )

    product = Product(
        name="Inactive Product",
        slug="inactive-product",
        sku="INACT-001",
        price=Decimal("10.00"),
        category_id=category.id,
        is_active=False,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.is_active is False


def test_product_timestamps_are_timezone_aware(session):
    category = _create_category(session, name="Time Cat", slug="time-cat")

    product = Product(
        name="Timestamp Product",
        slug="timestamp-product",
        sku="TIME-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    assert isinstance(product.created_at, datetime)
    assert isinstance(product.updated_at, datetime)

    assert product.created_at.tzinfo is not None
    assert product.updated_at.tzinfo is not None

    assert product.created_at.utcoffset() is not None
    assert product.updated_at.utcoffset() is not None


def test_product_updated_at_changes_on_update(session):
    category = _create_category(session, name="Update Cat", slug="update-cat")

    product = Product(
        name="Before Update Product",
        slug="before-update-product",
        sku="UPD-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    original_updated_at = product.updated_at

    time.sleep(0.01)

    product.name = "After Update Product"
    session.add(product)
    session.commit()
    session.refresh(product)

    assert product.updated_at > original_updated_at


def test_product_table_name():
    assert Product.__tablename__ == "products"


def test_product_required_columns_are_not_nullable(engine):
    columns = inspect(engine).get_columns("products")

    required_columns = {
        "name",
        "slug",
        "sku",
        "price",
        "stock_quantity",
        "category_id",
        "is_active",
        "created_at",
        "updated_at",
    }

    column_map = {column["name"]: column for column in columns}

    for column_name in required_columns:
        assert column_map[column_name]["nullable"] is False


def test_product_check_constraints_exist(engine):
    constraints = inspect(engine).get_check_constraints("products")

    constraint_names = {constraint["name"] for constraint in constraints}

    assert "ck_products_price_positive" in constraint_names
    assert "ck_products_stock_quantity_not_negative" in constraint_names


def test_product_category_id_index_exists(engine):
    indexes = inspect(engine).get_indexes("products")

    index_names = {index["name"] for index in indexes}

    assert "ix_products_category_id" in index_names


def test_product_sku_and_slug_have_unique_constraints(engine):
    constraints = inspect(engine).get_unique_constraints("products")

    unique_columns = {
        tuple(constraint["column_names"]) for constraint in constraints
    }

    assert ("sku",) in unique_columns
    assert ("slug",) in unique_columns


def test_product_category_on_delete_restrict(session):
    category = _create_category(
        session, name="Restrict Cat", slug="restrict-cat"
    )

    product = Product(
        name="Restricted Product",
        slug="restricted-product",
        sku="RESTRICT-001",
        price=Decimal("10.00"),
        category_id=category.id,
    )

    session.add(product)
    session.commit()
    session.refresh(product)

    session.delete(category)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

    refreshed_category = session.get(Category, category.id)
    refreshed_product = session.get(Product, product.id)

    assert refreshed_category is not None
    assert refreshed_product is not None


# ---------------------------------------------------------------------------
# Helper factories
# ---------------------------------------------------------------------------


def _create_user(
    session, email=None, first_name="Helper", last_name="User"
):
    """Helper to create a user for address/order tests."""
    if email is None:
        email = f"helper-{uuid.uuid4()}@example.com"
    user = User(
        email=email,
        password_hash="hashed_password",
        first_name=first_name,
        last_name=last_name,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _create_address(
    session,
    user_id,
    full_name="John Doe",
    phone="+923001234567",
    address_line="123 Main Street",
    city="Karachi",
    postal_code="74000",
    is_default=False,
):
    """Helper to create an address for order tests."""
    address = Address(
        user_id=user_id,
        full_name=full_name,
        phone=phone,
        address_line=address_line,
        city=city,
        postal_code=postal_code,
        is_default=is_default,
    )
    session.add(address)
    session.commit()
    session.refresh(address)
    return address


def _create_product(
    session,
    category_id,
    name=None,
    slug=None,
    sku=None,
    price=Decimal("29.99"),
):
    """Helper to create a product for order item tests."""
    if name is None:
        name = f"Test Product {uuid.uuid4().hex}"
    if slug is None:
        slug = f"test-product-{uuid.uuid4().hex}"
    if sku is None:
        sku = f"TEST-SKU-{uuid.uuid4().hex}"
    product = Product(
        name=name,
        slug=slug,
        sku=sku,
        price=price,
        category_id=category_id,
    )
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


def _create_order(
    session,
    user_id,
    address_id=None,
    order_number=None,
    delivery_full_name="John Doe",
    delivery_phone="+923001234567",
    delivery_address_line="123 Main Street",
    delivery_city="Karachi",
    delivery_postal_code="74000",
    status=OrderStatus.pending,
    payment_method=PaymentMethod.cod,
    payment_status=PaymentStatus.pending,
    subtotal=Decimal("100.00"),
    shipping_fee=Decimal("10.00"),
    total=Decimal("110.00"),
):
    """Helper to create an order."""
    if order_number is None:
        order_number = f"ORD-TEST-{uuid.uuid4().hex[:16]}"
    order = Order(
        order_number=order_number,
        user_id=user_id,
        address_id=address_id,
        delivery_full_name=delivery_full_name,
        delivery_phone=delivery_phone,
        delivery_address_line=delivery_address_line,
        delivery_city=delivery_city,
        delivery_postal_code=delivery_postal_code,
        status=status,
        payment_method=payment_method,
        payment_status=payment_status,
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        total=total,
    )
    session.add(order)
    session.commit()
    session.refresh(order)
    return order


# ---------------------------------------------------------------------------
# OrderStatus enum tests
# ---------------------------------------------------------------------------


def test_order_status_values():
    assert OrderStatus.pending.value == "pending"
    assert OrderStatus.confirmed.value == "confirmed"
    assert OrderStatus.processing.value == "processing"
    assert OrderStatus.shipped.value == "shipped"
    assert OrderStatus.delivered.value == "delivered"
    assert OrderStatus.cancelled.value == "cancelled"


def test_order_status_has_exactly_six_members():
    assert len(OrderStatus) == 6


def test_invalid_order_status_raises_value_error():
    with pytest.raises(ValueError):
        OrderStatus("returned")


# ---------------------------------------------------------------------------
# PaymentMethod enum tests
# ---------------------------------------------------------------------------


def test_payment_method_values():
    assert PaymentMethod.cod.value == "cod"


def test_payment_method_has_exactly_one_member():
    assert len(PaymentMethod) == 1


def test_invalid_payment_method_raises_value_error():
    with pytest.raises(ValueError):
        PaymentMethod("credit_card")


# ---------------------------------------------------------------------------
# PaymentStatus enum tests
# ---------------------------------------------------------------------------


def test_payment_status_values():
    assert PaymentStatus.pending.value == "pending"
    assert PaymentStatus.paid.value == "paid"
    assert PaymentStatus.failed.value == "failed"
    assert PaymentStatus.refunded.value == "refunded"


def test_payment_status_has_exactly_four_members():
    assert len(PaymentStatus) == 4


def test_invalid_payment_status_raises_value_error():
    with pytest.raises(ValueError):
        PaymentStatus("expired")


# ---------------------------------------------------------------------------
# Address model tests
# ---------------------------------------------------------------------------


def test_address_creation(session):
    user = _create_user(session, email="addr-create@example.com")

    address = Address(
        user_id=user.id,
        full_name="John Doe",
        phone="+923001234567",
        address_line="123 Main Street",
        city="Karachi",
        postal_code="74000",
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    assert isinstance(address.id, uuid.UUID)
    assert address.user_id == user.id
    assert address.full_name == "John Doe"
    assert address.phone == "+923001234567"
    assert address.address_line == "123 Main Street"
    assert address.city == "Karachi"
    assert address.postal_code == "74000"


def test_address_default_is_default_is_false(session):
    user = _create_user(session, email="addr-default@example.com")

    address = Address(
        user_id=user.id,
        full_name="Jane Doe",
        phone="+923009876543",
        address_line="456 Oak Avenue",
        city="Lahore",
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    assert address.is_default is False


def test_address_can_be_set_as_default(session):
    user = _create_user(session, email="addr-setdefault@example.com")

    address = Address(
        user_id=user.id,
        full_name="Jane Doe",
        phone="+923009876543",
        address_line="456 Oak Avenue",
        city="Lahore",
        is_default=True,
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    assert address.is_default is True


def test_address_postal_code_is_nullable(session):
    user = _create_user(session, email="addr-nullpostal@example.com")

    address = Address(
        user_id=user.id,
        full_name="No Postal",
        phone="+923001111111",
        address_line="789 Elm Street",
        city="Islamabad",
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    assert address.postal_code is None


def test_address_postal_code_can_be_set(session):
    user = _create_user(session, email="addr-postal@example.com")

    address = Address(
        user_id=user.id,
        full_name="With Postal",
        phone="+923002222222",
        address_line="101 Pine Road",
        city="Rawalpindi",
        postal_code="46000",
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    assert address.postal_code == "46000"


def test_address_user_id_is_required(session):
    address = Address(
        user_id=None,
        full_name="No User",
        phone="+923003333333",
        address_line="999 Nowhere Street",
        city="Peshawar",
    )

    session.add(address)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_address_required_fields_cannot_be_null(session):
    user = _create_user(session, email="addr-req@example.com")

    # Missing full_name
    address = Address(
        user_id=user.id,
        full_name=None,
        phone="+923004444444",
        address_line="123 Street",
        city="City",
    )

    session.add(address)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_address_timestamps_are_timezone_aware(session):
    user = _create_user(session, email="addr-time@example.com")

    address = Address(
        user_id=user.id,
        full_name="Time Address",
        phone="+923005555555",
        address_line="123 Time Street",
        city="City",
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    assert isinstance(address.created_at, datetime)
    assert isinstance(address.updated_at, datetime)

    assert address.created_at.tzinfo is not None
    assert address.updated_at.tzinfo is not None

    assert address.created_at.utcoffset() is not None
    assert address.updated_at.utcoffset() is not None


def test_address_updated_at_changes_on_update(session):
    user = _create_user(session, email="addr-upd@example.com")

    address = Address(
        user_id=user.id,
        full_name="Before Update",
        phone="+923006666666",
        address_line="123 Update Street",
        city="City",
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    original_updated_at = address.updated_at

    time.sleep(0.01)

    address.full_name = "After Update"
    session.add(address)
    session.commit()
    session.refresh(address)

    assert address.updated_at > original_updated_at


def test_address_table_name():
    assert Address.__tablename__ == "addresses"


def test_address_required_columns_are_not_nullable(engine):
    columns = inspect(engine).get_columns("addresses")

    required_columns = {
        "user_id",
        "full_name",
        "phone",
        "address_line",
        "city",
        "is_default",
        "created_at",
        "updated_at",
    }

    column_map = {column["name"]: column for column in columns}

    for column_name in required_columns:
        assert column_map[column_name]["nullable"] is False


def test_address_postal_code_is_nullable_column(engine):
    columns = inspect(engine).get_columns("addresses")
    column_map = {column["name"]: column for column in columns}

    assert column_map["postal_code"]["nullable"] is True


def test_address_user_id_index_exists(engine):
    indexes = inspect(engine).get_indexes("addresses")
    index_names = {index["name"] for index in indexes}

    assert "ix_addresses_user_id" in index_names


def test_address_user_on_delete_restrict(session):
    user = _create_user(session, email="addr-restrict@example.com")

    address = Address(
        user_id=user.id,
        full_name="Restricted Address",
        phone="+923007777777",
        address_line="123 Restrict Street",
        city="City",
    )

    session.add(address)
    session.commit()
    session.refresh(address)

    session.delete(user)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

    refreshed_user = session.get(User, user.id)
    refreshed_address = session.get(Address, address.id)

    assert refreshed_user is not None
    assert refreshed_address is not None


def test_address_user_cannot_have_two_default_addresses(session):
    user = _create_user(session, email="addr-twodefault@example.com")

    first_default = Address(
        user_id=user.id,
        full_name="Default One",
        phone="+923001111111",
        address_line="111 First Street",
        city="Karachi",
        is_default=True,
    )

    second_default = Address(
        user_id=user.id,
        full_name="Default Two",
        phone="+923002222222",
        address_line="222 Second Street",
        city="Karachi",
        is_default=True,
    )

    session.add(first_default)
    session.commit()

    session.add(second_default)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_address_different_users_can_each_have_one_default(session):
    user_a = _create_user(
        session,
        email="addr-usera@example.com",
        first_name="UserA",
        last_name="One",
    )
    user_b = _create_user(
        session,
        email="addr-userb@example.com",
        first_name="UserB",
        last_name="Two",
    )

    default_a = Address(
        user_id=user_a.id,
        full_name="User A Default",
        phone="+923001111111",
        address_line="111 A Street",
        city="Karachi",
        is_default=True,
    )

    default_b = Address(
        user_id=user_b.id,
        full_name="User B Default",
        phone="+923002222222",
        address_line="222 B Street",
        city="Lahore",
        is_default=True,
    )

    session.add(default_a)
    session.add(default_b)
    session.commit()
    session.refresh(default_a)
    session.refresh(default_b)

    assert default_a.is_default is True
    assert default_b.is_default is True


def test_address_user_can_have_multiple_non_default_addresses(session):
    user = _create_user(session, email="addr-multinondef@example.com")

    addr1 = Address(
        user_id=user.id,
        full_name="Non Default One",
        phone="+923001111111",
        address_line="111 First Street",
        city="Karachi",
        is_default=False,
    )

    addr2 = Address(
        user_id=user.id,
        full_name="Non Default Two",
        phone="+923002222222",
        address_line="222 Second Street",
        city="Karachi",
        is_default=False,
    )

    addr3 = Address(
        user_id=user.id,
        full_name="Non Default Three",
        phone="+923003333333",
        address_line="333 Third Street",
        city="Karachi",
        is_default=False,
    )

    session.add_all([addr1, addr2, addr3])
    session.commit()
    session.refresh(addr1)
    session.refresh(addr2)
    session.refresh(addr3)

    assert addr1.is_default is False
    assert addr2.is_default is False
    assert addr3.is_default is False


def test_address_one_default_per_user_partial_index_exists(engine):
    indexes = inspect(engine).get_indexes("addresses")
    index_names = {index["name"] for index in indexes}

    assert "uq_addresses_one_default_per_user" in index_names


# ---------------------------------------------------------------------------
# Order model tests
# ---------------------------------------------------------------------------


def test_order_creation(session):
    user = _create_user(session, email="order-create@example.com")
    address = _create_address(session, user.id)

    order = Order(
        order_number="ORD-001",
        user_id=user.id,
        address_id=address.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        delivery_postal_code="74000",
        subtotal=Decimal("100.00"),
        shipping_fee=Decimal("10.00"),
        total=Decimal("110.00"),
    )

    session.add(order)
    session.commit()
    session.refresh(order)

    assert isinstance(order.id, uuid.UUID)
    assert order.order_number == "ORD-001"
    assert order.user_id == user.id
    assert order.address_id == address.id
    assert order.subtotal == Decimal("100.00")
    assert order.shipping_fee == Decimal("10.00")
    assert order.total == Decimal("110.00")


def test_order_defaults(session):
    user = _create_user(session, email="order-defaults@example.com")

    order = Order(
        order_number="ORD-DEF-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("50.00"),
        shipping_fee=Decimal("5.00"),
        total=Decimal("55.00"),
    )

    session.add(order)
    session.commit()
    session.refresh(order)

    assert order.status == OrderStatus.pending
    assert order.payment_method == PaymentMethod.cod
    assert order.payment_status == PaymentStatus.pending
    assert order.address_id is None
    assert order.delivery_postal_code is None


def test_order_status_can_be_set(session):
    user = _create_user(session, email="order-status@example.com")

    order = _create_order(
        session,
        user_id=user.id,
        order_number="ORD-STATUS-001",
        status=OrderStatus.confirmed,
    )

    assert order.status == OrderStatus.confirmed


def test_order_payment_status_can_be_set(session):
    user = _create_user(session, email="order-paystatus@example.com")

    order = _create_order(
        session,
        user_id=user.id,
        order_number="ORD-PAY-001",
        payment_status=PaymentStatus.paid,
    )

    assert order.payment_status == PaymentStatus.paid


def test_order_number_must_be_unique(session):
    user = _create_user(session, email="order-unique@example.com")

    first_order = Order(
        order_number="ORD-UNIQUE",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("100.00"),
        shipping_fee=Decimal("10.00"),
        total=Decimal("110.00"),
    )

    second_order = Order(
        order_number="ORD-UNIQUE",
        user_id=user.id,
        delivery_full_name="Jane Doe",
        delivery_phone="+923009876543",
        delivery_address_line="456 Oak Avenue",
        delivery_city="Lahore",
        subtotal=Decimal("200.00"),
        shipping_fee=Decimal("20.00"),
        total=Decimal("220.00"),
    )

    session.add(first_order)
    session.commit()

    session.add(second_order)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_order_decimal_precision(session):
    user = _create_user(session, email="order-precision@example.com")

    order = Order(
        order_number="ORD-PREC-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("99999999.99"),
        shipping_fee=Decimal("0.00"),
        total=Decimal("99999999.99"),
    )

    session.add(order)
    session.commit()
    session.refresh(order)

    assert order.subtotal == Decimal("99999999.99")
    assert order.total == Decimal("99999999.99")


def test_order_money_fields_are_decimal(session):
    user = _create_user(session, email="order-decimal@example.com")

    order = _create_order(
        session,
        user_id=user.id,
        order_number="ORD-DEC-001",
        subtotal=Decimal("123.45"),
        shipping_fee=Decimal("6.78"),
        total=Decimal("130.23"),
    )

    assert isinstance(order.subtotal, Decimal)
    assert isinstance(order.shipping_fee, Decimal)
    assert isinstance(order.total, Decimal)


def test_order_user_foreign_key(session):
    user = _create_user(session, email="order-fk@example.com")

    order = _create_order(
        session,
        user_id=user.id,
        order_number="ORD-FK-001",
    )

    assert order.user_id == user.id


def test_order_user_id_is_required(session):
    order = Order(
        order_number="ORD-NOUSER-001",
        user_id=None,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("100.00"),
        shipping_fee=Decimal("10.00"),
        total=Decimal("110.00"),
    )

    session.add(order)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_order_user_on_delete_restrict(session):
    user = _create_user(session, email="order-restrict@example.com")

    order = _create_order(
        session,
        user_id=user.id,
        order_number="ORD-RESTRICT-001",
    )

    session.delete(user)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

    refreshed_user = session.get(User, user.id)
    refreshed_order = session.get(Order, order.id)

    assert refreshed_user is not None
    assert refreshed_order is not None


def test_order_address_on_delete_set_null(session):
    user = _create_user(session, email="order-setnull@example.com")
    address = _create_address(session, user.id)

    order = _create_order(
        session,
        user_id=user.id,
        address_id=address.id,
        order_number="ORD-SETNULL-001",
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        delivery_postal_code="74000",
    )

    assert order.address_id == address.id

    session.delete(address)
    session.commit()
    session.refresh(order)

    assert order.address_id is None

    # Delivery snapshot must remain unchanged
    assert order.delivery_full_name == "John Doe"
    assert order.delivery_phone == "+923001234567"
    assert order.delivery_address_line == "123 Main Street"
    assert order.delivery_city == "Karachi"
    assert order.delivery_postal_code == "74000"


def test_order_address_id_is_nullable(session):
    user = _create_user(session, email="order-nulladdr@example.com")

    order = Order(
        order_number="ORD-NULLADDR-001",
        user_id=user.id,
        address_id=None,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("100.00"),
        shipping_fee=Decimal("10.00"),
        total=Decimal("110.00"),
    )

    session.add(order)
    session.commit()
    session.refresh(order)

    assert order.address_id is None


def test_order_delivery_snapshot_fields(session):
    user = _create_user(session, email="order-snapshot@example.com")
    address = _create_address(
        session,
        user.id,
        full_name="Snapshot Name",
        phone="+923008888888",
        address_line="999 Snapshot Road",
        city="Faisalabad",
        postal_code="38000",
    )

    order = _create_order(
        session,
        user_id=user.id,
        address_id=address.id,
        order_number="ORD-SNAP-001",
        delivery_full_name="Snapshot Name",
        delivery_phone="+923008888888",
        delivery_address_line="999 Snapshot Road",
        delivery_city="Faisalabad",
        delivery_postal_code="38000",
    )

    assert order.delivery_full_name == "Snapshot Name"
    assert order.delivery_phone == "+923008888888"
    assert order.delivery_address_line == "999 Snapshot Road"
    assert order.delivery_city == "Faisalabad"
    assert order.delivery_postal_code == "38000"


def test_order_delivery_postal_code_is_nullable(session):
    user = _create_user(session, email="order-nullpost@example.com")

    order = Order(
        order_number="ORD-NULLPOST-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        delivery_postal_code=None,
        subtotal=Decimal("100.00"),
        shipping_fee=Decimal("10.00"),
        total=Decimal("110.00"),
    )

    session.add(order)
    session.commit()
    session.refresh(order)

    assert order.delivery_postal_code is None


def test_order_subtotal_cannot_be_negative(session):
    user = _create_user(session, email="order-negsub@example.com")

    order = Order(
        order_number="ORD-NEGSUB-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("-10.00"),
        shipping_fee=Decimal("10.00"),
        total=Decimal("0.00"),
    )

    session.add(order)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_order_shipping_fee_cannot_be_negative(session):
    user = _create_user(session, email="order-negship@example.com")

    order = Order(
        order_number="ORD-NEGSHIP-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("100.00"),
        shipping_fee=Decimal("-5.00"),
        total=Decimal("95.00"),
    )

    session.add(order)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_order_total_cannot_be_negative(session):
    user = _create_user(session, email="order-negtotal@example.com")

    order = Order(
        order_number="ORD-NEGTOTAL-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("0.00"),
        shipping_fee=Decimal("0.00"),
        total=Decimal("-1.00"),
    )

    session.add(order)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_order_total_must_equal_subtotal_plus_shipping(session):
    user = _create_user(session, email="order-badtotal@example.com")

    order = Order(
        order_number="ORD-BADTOTAL-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("100.00"),
        shipping_fee=Decimal("10.00"),
        total=Decimal("999.99"),
    )

    session.add(order)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_order_zero_subtotal_and_shipping_is_valid(session):
    user = _create_user(session, email="order-zero@example.com")

    order = Order(
        order_number="ORD-ZERO-001",
        user_id=user.id,
        delivery_full_name="John Doe",
        delivery_phone="+923001234567",
        delivery_address_line="123 Main Street",
        delivery_city="Karachi",
        subtotal=Decimal("0.00"),
        shipping_fee=Decimal("0.00"),
        total=Decimal("0.00"),
    )

    session.add(order)
    session.commit()
    session.refresh(order)

    assert order.subtotal == Decimal("0.00")
    assert order.shipping_fee == Decimal("0.00")
    assert order.total == Decimal("0.00")


def test_order_timestamps_are_timezone_aware(session):
    user = _create_user(session, email="order-time@example.com")

    order = _create_order(
        session,
        user_id=user.id,
        order_number="ORD-TIME-001",
    )

    assert isinstance(order.created_at, datetime)
    assert isinstance(order.updated_at, datetime)

    assert order.created_at.tzinfo is not None
    assert order.updated_at.tzinfo is not None

    assert order.created_at.utcoffset() is not None
    assert order.updated_at.utcoffset() is not None


def test_order_updated_at_changes_on_update(session):
    user = _create_user(session, email="order-upd@example.com")

    order = _create_order(
        session,
        user_id=user.id,
        order_number="ORD-UPD-001",
    )

    original_updated_at = order.updated_at

    time.sleep(0.01)

    order.status = OrderStatus.confirmed
    session.add(order)
    session.commit()
    session.refresh(order)

    assert order.updated_at > original_updated_at


def test_order_table_name():
    assert Order.__tablename__ == "orders"


def test_order_required_columns_are_not_nullable(engine):
    columns = inspect(engine).get_columns("orders")

    required_columns = {
        "order_number",
        "user_id",
        "delivery_full_name",
        "delivery_phone",
        "delivery_address_line",
        "delivery_city",
        "status",
        "payment_method",
        "payment_status",
        "subtotal",
        "shipping_fee",
        "total",
        "created_at",
        "updated_at",
    }

    column_map = {column["name"]: column for column in columns}

    for column_name in required_columns:
        assert column_map[column_name]["nullable"] is False


def test_order_address_id_is_nullable_column(engine):
    columns = inspect(engine).get_columns("orders")
    column_map = {column["name"]: column for column in columns}

    assert column_map["address_id"]["nullable"] is True


def test_order_delivery_postal_code_is_nullable_column(engine):
    columns = inspect(engine).get_columns("orders")
    column_map = {column["name"]: column for column in columns}

    assert column_map["delivery_postal_code"]["nullable"] is True


def test_order_check_constraints_exist(engine):
    constraints = inspect(engine).get_check_constraints("orders")

    constraint_names = {constraint["name"] for constraint in constraints}

    assert "ck_orders_subtotal_not_negative" in constraint_names
    assert "ck_orders_shipping_fee_not_negative" in constraint_names
    assert "ck_orders_total_not_negative" in constraint_names
    assert "ck_orders_total_equals_subtotal_plus_shipping" in constraint_names


def test_order_indexes_exist(engine):
    indexes = inspect(engine).get_indexes("orders")
    index_names = {index["name"] for index in indexes}

    assert "ix_orders_user_id" in index_names
    assert "ix_orders_address_id" in index_names
    assert "ix_orders_status" in index_names
    assert "ix_orders_created_at" in index_names


def test_order_number_has_unique_constraint(engine):
    constraints = inspect(engine).get_unique_constraints("orders")

    unique_columns = {
        tuple(constraint["column_names"]) for constraint in constraints
    }

    assert ("order_number",) in unique_columns


def test_order_status_uses_postgresql_enum(engine):
    status_type = Order.__table__.c.status.type

    assert isinstance(status_type, Enum)
    assert status_type.native_enum is True

    result = (
        engine.connect()
        .execute(
            text(
                """
            SELECT e.enumlabel
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_type t ON t.oid = a.atttypid
            JOIN pg_enum e ON e.enumtypid = t.oid
            WHERE n.nspname = current_schema()
              AND c.relname = 'orders'
              AND a.attname = 'status'
            ORDER BY e.enumsortorder
            """
            )
        )
        .scalars()
        .all()
    )

    assert result == [
        "pending",
        "confirmed",
        "processing",
        "shipped",
        "delivered",
        "cancelled",
    ]


def test_order_payment_method_uses_postgresql_enum(engine):
    pm_type = Order.__table__.c.payment_method.type

    assert isinstance(pm_type, Enum)
    assert pm_type.native_enum is True

    result = (
        engine.connect()
        .execute(
            text(
                """
            SELECT e.enumlabel
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_type t ON t.oid = a.atttypid
            JOIN pg_enum e ON e.enumtypid = t.oid
            WHERE n.nspname = current_schema()
              AND c.relname = 'orders'
              AND a.attname = 'payment_method'
            ORDER BY e.enumsortorder
            """
            )
        )
        .scalars()
        .all()
    )

    assert result == ["cod"]


def test_order_payment_status_uses_postgresql_enum(engine):
    ps_type = Order.__table__.c.payment_status.type

    assert isinstance(ps_type, Enum)
    assert ps_type.native_enum is True

    result = (
        engine.connect()
        .execute(
            text(
                """
            SELECT e.enumlabel
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_type t ON t.oid = a.atttypid
            JOIN pg_enum e ON e.enumtypid = t.oid
            WHERE n.nspname = current_schema()
              AND c.relname = 'orders'
              AND a.attname = 'payment_status'
            ORDER BY e.enumsortorder
            """
            )
        )
        .scalars()
        .all()
    )

    assert result == ["pending", "paid", "failed", "refunded"]


# ---------------------------------------------------------------------------
# OrderItem model tests
# ---------------------------------------------------------------------------


def _create_order_item(
    session,
    order_id,
    product_id=None,
    product_name="Test Product",
    product_sku="SKU-001",
    unit_price=Decimal("29.99"),
    quantity=2,
    total_price=Decimal("59.98"),
):
    """Helper to create an OrderItem for testing."""
    item = OrderItem(
        order_id=order_id,
        product_id=product_id,
        product_name=product_name,
        product_sku=product_sku,
        unit_price=unit_price,
        quantity=quantity,
        total_price=total_price,
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


class TestOrderItemCreation:
    """Tests for OrderItem creation and defaults."""

    def test_create_order_item(self, session):
        """Test creating an OrderItem with all required fields."""
        user = _create_user(session)
        order = _create_order(session, user.id)
        item = _create_order_item(session, order.id)

        assert item.id is not None
        assert isinstance(item.id, uuid.UUID)
        assert item.order_id == order.id
        assert item.product_id is None
        assert item.product_name == "Test Product"
        assert item.product_sku == "SKU-001"
        assert item.unit_price == Decimal("29.99")
        assert item.quantity == 2
        assert item.total_price == Decimal("59.98")

    def test_order_item_with_product(self, session):
        """Test creating an OrderItem with a product reference."""
        user = _create_user(session)
        category = _create_category(session)
        product = _create_product(session, category.id)
        order = _create_order(session, user.id)

        item = _create_order_item(
            session,
            order.id,
            product_id=product.id,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=product.price,
            quantity=1,
            total_price=product.price,
        )

        assert item.product_id == product.id
        assert item.product_name == product.name
        assert item.product_sku == product.sku

    def test_order_item_uuid_primary_key(self, session):
        """Test that OrderItem uses UUID primary key."""
        user = _create_user(session)
        order = _create_order(session, user.id)
        item = _create_order_item(session, order.id)

        assert isinstance(item.id, uuid.UUID)
        assert str(item.id)  # UUID is serializable

    def test_order_item_decimal_precision(self, session):
        """Test that money fields maintain Decimal precision."""
        user = _create_user(session)
        order = _create_order(session, user.id)
        item = _create_order_item(
            session,
            order.id,
            unit_price=Decimal("1234.56"),
            quantity=2,
            total_price=Decimal("2469.12"),
        )

        assert item.unit_price == Decimal("1234.56")
        assert item.total_price == Decimal("2469.12")
        assert isinstance(item.unit_price, Decimal)
        assert isinstance(item.total_price, Decimal)


class TestOrderItemConstraints:
    """Tests for OrderItem constraints."""

    def test_order_item_quantity_must_be_positive(self, session):
        """Test that quantity must be greater than 0."""
        user = _create_user(session)
        order = _create_order(session, user.id)

        item = OrderItem(
            order_id=order.id,
            product_name="Test",
            product_sku="SKU",
            unit_price=Decimal("10.00"),
            quantity=0,
            total_price=Decimal("0.00"),
        )
        session.add(item)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_item_negative_quantity_rejected(self, session):
        """Test that negative quantity is rejected."""
        user = _create_user(session)
        order = _create_order(session, user.id)

        item = OrderItem(
            order_id=order.id,
            product_name="Test",
            product_sku="SKU",
            unit_price=Decimal("10.00"),
            quantity=-1,
            total_price=Decimal("-10.00"),
        )
        session.add(item)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_item_negative_unit_price_rejected(self, session):
        """Test that negative unit_price is rejected."""
        user = _create_user(session)
        order = _create_order(session, user.id)

        item = OrderItem(
            order_id=order.id,
            product_name="Test",
            product_sku="SKU",
            unit_price=Decimal("-10.00"),
            quantity=1,
            total_price=Decimal("-10.00"),
        )
        session.add(item)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_item_total_price_cannot_be_negative(self, session):
        """Test that total_price cannot be negative."""
        user = _create_user(session)
        order = _create_order(session, user.id)

        item = OrderItem(
            order_id=order.id,
            product_name="Test",
            product_sku="SKU",
            unit_price=Decimal("10.00"),
            quantity=1,
            total_price=Decimal("-10.00"),
        )
        session.add(item)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_item_zero_price_allowed(self, session):
        """Test that zero unit_price and zero total_price are valid."""
        user = _create_user(session)
        order = _create_order(session, user.id)

        item = _create_order_item(
            session,
            order.id,
            unit_price=Decimal("0.00"),
            quantity=1,
            total_price=Decimal("0.00"),
        )

        assert item.unit_price == Decimal("0.00")
        assert item.total_price == Decimal("0.00")

    def test_order_item_total_price_must_match_quantity(self, session):
        """Test that total_price must equal unit_price * quantity."""
        user = _create_user(session)
        order = _create_order(session, user.id)

        item = OrderItem(
            order_id=order.id,
            product_name="Test",
            product_sku="SKU",
            unit_price=Decimal("10.00"),
            quantity=3,
            total_price=Decimal("25.00"),  # Should be 30.00
        )
        session.add(item)

        with pytest.raises(IntegrityError):
            session.commit()


class TestOrderItemForeignKeys:
    """Tests for OrderItem foreign key relationships."""

    def test_order_item_order_fk_restrict_delete(self, session, engine):
        """Test that deleting an order with items is restricted."""
        user = _create_user(session)
        order = _create_order(session, user.id)
        _create_order_item(session, order.id)

        # Try to delete the order
        session.delete(order)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_item_product_fk_set_null_on_delete(self, session, engine):
        """Test that deleting a product sets product_id to NULL."""
        user = _create_user(session)
        category = _create_category(session)
        product = _create_product(session, category.id)
        order = _create_order(session, user.id)
        item = _create_order_item(
            session,
            order.id,
            product_id=product.id,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=product.price,
            quantity=1,
            total_price=product.price,
        )
        item_id = item.id

        # Delete the product
        session.delete(product)
        session.commit()

        # Verify the order item still exists with product_id = NULL
        result = session.exec(
            select(OrderItem).where(OrderItem.id == item_id)
        ).first()
        assert result is not None
        assert result.product_id is None
        # Historical snapshot fields are preserved
        assert result.product_name == product.name
        assert result.product_sku == product.sku
        assert result.unit_price == product.price
        assert result.quantity == 1
        assert result.total_price == product.price

    def test_order_item_nullable_product_id(self, session):
        """Test that product_id can be NULL."""
        user = _create_user(session)
        order = _create_order(session, user.id)
        item = _create_order_item(session, order.id, product_id=None)

        assert item.product_id is None


class TestOrderItemIndexes:
    """Tests for OrderItem indexes."""

    def test_order_item_indexes_exist(self, engine):
        """Test that expected indexes exist on order_items table."""
        inspector = inspect(engine)
        indexes = inspector.get_indexes("order_items")
        index_names = {idx["name"] for idx in indexes}

        assert "ix_order_items_order_id" in index_names
        assert "ix_order_items_product_id" in index_names


class TestOrderItemCheckConstraints:
    """Tests for OrderItem check constraints."""

    def test_order_item_check_constraints_exist(self, engine):
        """Test that expected check constraints exist on order_items table."""
        inspector = inspect(engine)
        constraints = inspector.get_check_constraints("order_items")
        constraint_names = {c["name"] for c in constraints}

        assert "ck_order_items_quantity_positive" in constraint_names
        assert "ck_order_items_unit_price_not_negative" in constraint_names
        assert "ck_order_items_total_price_not_negative" in constraint_names
        assert "ck_order_items_total_price_matches_quantity" in constraint_names


# ---------------------------------------------------------------------------
# AuthSession model tests
# ---------------------------------------------------------------------------


def _create_auth_session(
    session,
    user_id,
    refresh_token_hash=None,
    user_agent="Mozilla/5.0",
    ip_address="192.168.1.1",
    expires_at=None,
):
    """Helper to create an AuthSession for testing."""
    if refresh_token_hash is None:
        refresh_token_hash = f"hash_{uuid.uuid4().hex}"
    if expires_at is None:
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    auth_session = AuthSession(
        user_id=user_id,
        refresh_token_hash=refresh_token_hash,
        user_agent=user_agent,
        ip_address=ip_address,
        expires_at=expires_at,
    )
    session.add(auth_session)
    session.commit()
    session.refresh(auth_session)
    return auth_session


class TestAuthSessionCreation:
    """Tests for AuthSession creation and defaults."""

    def test_create_auth_session(self, session):
        """Test creating an AuthSession with all fields."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id)

        assert auth_session.id is not None
        assert isinstance(auth_session.id, uuid.UUID)
        assert auth_session.user_id == user.id
        assert auth_session.refresh_token_hash.startswith("hash_")
        assert auth_session.user_agent == "Mozilla/5.0"
        assert auth_session.ip_address == "192.168.1.1"
        assert auth_session.expires_at is not None
        assert auth_session.created_at is not None
        assert auth_session.revoked_at is None

    def test_auth_session_uuid_primary_key(self, session):
        """Test that AuthSession uses UUID primary key."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id)

        assert isinstance(auth_session.id, uuid.UUID)

    def test_auth_session_created_at_default(self, session):
        """Test that created_at has a default value."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id)

        assert auth_session.created_at is not None
        assert auth_session.created_at.tzinfo is not None

    def test_auth_session_timezone_aware_timestamps(self, session):
        """Test that all timestamp fields are timezone-aware."""
        user = _create_user(session)
        expires = datetime.now(timezone.utc) + timedelta(days=7)
        auth_session = _create_auth_session(
            session, user.id, expires_at=expires
        )

        assert auth_session.expires_at.tzinfo is not None
        assert auth_session.created_at.tzinfo is not None


class TestAuthSessionNullableFields:
    """Tests for AuthSession nullable fields."""

    def test_auth_session_nullable_user_agent(self, session):
        """Test that user_agent can be NULL."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id, user_agent=None)

        assert auth_session.user_agent is None

    def test_auth_session_nullable_ip_address(self, session):
        """Test that ip_address can be NULL."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id, ip_address=None)

        assert auth_session.ip_address is None

    def test_auth_session_nullable_revoked_at(self, session):
        """Test that revoked_at can be NULL (active session)."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id)

        assert auth_session.revoked_at is None


class TestAuthSessionUniqueConstraint:
    """Tests for AuthSession unique constraints."""

    def test_auth_session_unique_refresh_token_hash(self, session):
        """Test that refresh_token_hash must be unique."""
        user = _create_user(session)
        token_hash = f"unique_hash_{uuid.uuid4().hex}"

        _create_auth_session(session, user.id, refresh_token_hash=token_hash)

        # Try to create another session with the same hash
        duplicate = AuthSession(
            user_id=user.id,
            refresh_token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )
        session.add(duplicate)

        with pytest.raises(IntegrityError):
            session.commit()


class TestAuthSessionForeignKey:
    """Tests for AuthSession foreign key relationships."""

    def test_auth_session_user_fk_cascade_delete(self, session, engine):
        """Test that deleting a user cascades to their auth sessions."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id)
        session_id = auth_session.id

        # Delete the user
        session.delete(user)
        session.commit()

        # Verify the session was deleted
        result = session.exec(
            select(AuthSession).where(AuthSession.id == session_id)
        ).first()
        assert result is None


class TestAuthSessionRevocation:
    """Tests for AuthSession revocation behavior."""

    def test_auth_session_revocation(self, session):
        """Test that revoking a session sets revoked_at."""
        user = _create_user(session)
        auth_session = _create_auth_session(session, user.id)

        assert auth_session.revoked_at is None

        # Revoke the session
        revoke_time = datetime.now(timezone.utc)
        auth_session.revoked_at = revoke_time
        session.add(auth_session)
        session.commit()
        session.refresh(auth_session)

        assert auth_session.revoked_at is not None
        assert auth_session.revoked_at.tzinfo is not None

    def test_auth_session_expired_can_be_stored(self, session):
        """Test that expired sessions can be stored."""
        user = _create_user(session)
        past_time = datetime.now(timezone.utc) - timedelta(days=1)
        auth_session = _create_auth_session(
            session, user.id, expires_at=past_time
        )

        assert auth_session.expires_at < datetime.now(timezone.utc)


class TestAuthSessionIndexes:
    """Tests for AuthSession indexes."""

    def test_auth_session_indexes_exist(self, engine):
        """Test that expected indexes exist on auth_sessions table."""
        inspector = inspect(engine)
        indexes = inspector.get_indexes("auth_sessions")
        index_names = {idx["name"] for idx in indexes}

        assert "ix_auth_sessions_user_id" in index_names
        assert "ix_auth_sessions_expires_at" in index_names


# ---------------------------------------------------------------------------
# StoreSetting model tests
# ---------------------------------------------------------------------------


def _create_store_setting(
    session,
    key=None,
    value="test_value",
    description=None,
):
    """Helper to create a StoreSetting for testing."""
    if key is None:
        key = f"test_key_{uuid.uuid4().hex}"
    setting = StoreSetting(
        key=key,
        value=value,
        description=description,
    )
    session.add(setting)
    session.commit()
    session.refresh(setting)
    return setting


class TestStoreSettingCreation:
    """Tests for StoreSetting creation and defaults."""

    def test_create_store_setting(self, session):
        """Test creating a StoreSetting with all fields."""
        setting = _create_store_setting(
            session,
            key="store_name",
            value="DeskSpace Store",
            description="The name of the store",
        )

        assert setting.id is not None
        assert isinstance(setting.id, uuid.UUID)
        assert setting.key == "store_name"
        assert setting.value == "DeskSpace Store"
        assert setting.description == "The name of the store"

    def test_store_setting_uuid_primary_key(self, session):
        """Test that StoreSetting uses UUID primary key."""
        setting = _create_store_setting(session)

        assert isinstance(setting.id, uuid.UUID)
        assert str(setting.id)

    def test_store_setting_required_fields(self, session):
        """Test that key and value are required."""
        # Missing key
        setting = StoreSetting(value="test")
        session.add(setting)

        with pytest.raises(IntegrityError):
            session.commit()

        session.rollback()

    def test_store_setting_nullable_description(self, session):
        """Test that description can be NULL."""
        setting = _create_store_setting(session, description=None)

        assert setting.description is None

    def test_store_setting_description_can_be_set(self, session):
        """Test that description can be set."""
        setting = _create_store_setting(
            session, description="A test description"
        )

        assert setting.description == "A test description"


class TestStoreSettingConstraints:
    """Tests for StoreSetting constraints."""

    def test_store_setting_unique_key(self, session):
        """Test that key must be unique."""
        key = f"unique_key_{uuid.uuid4().hex}"
        _create_store_setting(session, key=key, value="first")

        duplicate = StoreSetting(key=key, value="second")
        session.add(duplicate)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_store_setting_timestamp_timezone_aware(self, session):
        """Test that updated_at is timezone-aware."""
        setting = _create_store_setting(session)

        assert isinstance(setting.updated_at, datetime)
        assert setting.updated_at.tzinfo is not None
        assert setting.updated_at.utcoffset() is not None

    def test_store_setting_updated_at_changes_on_update(self, session):
        """Test that updated_at changes when the setting is modified."""
        setting = _create_store_setting(session)
        original_updated_at = setting.updated_at

        time.sleep(0.01)

        setting.value = "new_value"
        session.add(setting)
        session.commit()
        session.refresh(setting)

        assert setting.updated_at > original_updated_at


class TestStoreSettingTableStructure:
    """Tests for StoreSetting table structure."""

    def test_store_setting_table_name(self):
        """Test that table name is store_settings."""
        assert StoreSetting.__tablename__ == "store_settings"

    def test_store_setting_column_nullability(self, engine):
        """Test column nullability for store_settings table."""
        columns = inspect(engine).get_columns("store_settings")
        column_map = {column["name"]: column for column in columns}

        # Required columns
        assert column_map["key"]["nullable"] is False
        assert column_map["value"]["nullable"] is False
        assert column_map["updated_at"]["nullable"] is False

        # Nullable columns
        assert column_map["description"]["nullable"] is True

    def test_store_setting_unique_constraint(self, engine):
        """Test that key has a unique constraint."""
        constraints = inspect(engine).get_unique_constraints("store_settings")
        unique_columns = {
            tuple(constraint["column_names"]) for constraint in constraints
        }

        assert ("key",) in unique_columns


# ---------------------------------------------------------------------------
# OrderSequence model tests
# ---------------------------------------------------------------------------


def _create_order_sequence(
    session,
    year=2026,
    last_value=0,
):
    """Helper to create an OrderSequence for testing."""
    sequence = OrderSequence(
        year=year,
        last_value=last_value,
    )
    session.add(sequence)
    session.commit()
    session.refresh(sequence)
    return sequence


class TestOrderSequenceCreation:
    """Tests for OrderSequence creation and defaults."""

    def test_create_order_sequence(self, session):
        """Test creating an OrderSequence with all fields."""
        sequence = _create_order_sequence(session, year=2026, last_value=100)

        assert sequence.id is not None
        assert isinstance(sequence.id, uuid.UUID)
        assert sequence.year == 2026
        assert sequence.last_value == 100

    def test_order_sequence_default_last_value(self, session):
        """Test that last_value defaults to 0."""
        sequence = OrderSequence(year=2027)
        session.add(sequence)
        session.commit()
        session.refresh(sequence)

        assert sequence.last_value == 0

    def test_order_sequence_uuid_primary_key(self, session):
        """Test that OrderSequence uses UUID primary key."""
        sequence = _create_order_sequence(
            session,
            year=2000 + uuid.uuid4().int % 8000,
            )

        assert isinstance(sequence.id, uuid.UUID)
        assert str(sequence.id)


class TestOrderSequenceConstraints:
    """Tests for OrderSequence constraints."""

    def test_order_sequence_unique_year(self, session):
        """Test that year must be unique."""
        _create_order_sequence(session, year=2028)

        duplicate = OrderSequence(year=2028, last_value=5)
        session.add(duplicate)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_sequence_invalid_year_too_low(self, session):
        """Test that year below 2000 is rejected."""
        sequence = OrderSequence(year=1999, last_value=0)
        session.add(sequence)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_sequence_invalid_year_too_high(self, session):
        """Test that year above 9999 is rejected."""
        sequence = OrderSequence(year=10000, last_value=0)
        session.add(sequence)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_sequence_negative_last_value_rejected(self, session):
        """Test that negative last_value is rejected."""
        sequence = OrderSequence(year=2029, last_value=-1)
        session.add(sequence)

        with pytest.raises(IntegrityError):
            session.commit()

    def test_order_sequence_zero_last_value_allowed(self, session):
        """Test that zero last_value is allowed."""
        sequence = _create_order_sequence(session, year=2030, last_value=0)

        assert sequence.last_value == 0

    def test_order_sequence_timestamp_behavior(self, session):
        """Test that updated_at is timezone-aware and updates on modification."""
        sequence = _create_order_sequence(session, year=2031)

        assert isinstance(sequence.updated_at, datetime)
        assert sequence.updated_at.tzinfo is not None
        assert sequence.updated_at.utcoffset() is not None

        original_updated_at = sequence.updated_at
        time.sleep(0.01)

        sequence.last_value = 10
        session.add(sequence)
        session.commit()
        session.refresh(sequence)

        assert sequence.updated_at > original_updated_at


class TestOrderSequenceTableStructure:
    """Tests for OrderSequence table structure."""

    def test_order_sequence_table_name(self):
        """Test that table name is order_sequences."""
        assert OrderSequence.__tablename__ == "order_sequences"

    def test_order_sequence_column_nullability(self, engine):
        """Test column nullability for order_sequences table."""
        columns = inspect(engine).get_columns("order_sequences")
        column_map = {column["name"]: column for column in columns}

        # All columns should be NOT NULL
        assert column_map["year"]["nullable"] is False
        assert column_map["last_value"]["nullable"] is False
        assert column_map["updated_at"]["nullable"] is False

    def test_order_sequence_check_constraints_exist(self, engine):
        """Test that check constraints exist on order_sequences table."""
        constraints = inspect(engine).get_check_constraints("order_sequences")
        constraint_names = {c["name"] for c in constraints}

        assert "ck_order_sequences_year_range" in constraint_names
        assert "ck_order_sequences_last_value_range" in constraint_names

    def test_order_sequence_unique_constraint(self, engine):
        """Test that year has a unique constraint."""
        constraints = inspect(engine).get_unique_constraints("order_sequences")
        unique_columns = {
            tuple(constraint["column_names"]) for constraint in constraints
        }

        assert ("year",) in unique_columns


class TestOrderSequenceAllocation:
    """Tests for atomic order sequence allocation."""

    def test_allocate_order_number_basic(self, engine):
        """Test basic order number allocation."""
        order_number = allocate_order_number(engine, year=2040)

        assert order_number == "DS-2040-000001"

    def test_allocate_order_number_sequential(self, engine):
        """Test that repeated allocations return sequential values."""
        first = allocate_order_number(engine, year=2041)
        second = allocate_order_number(engine, year=2041)
        third = allocate_order_number(engine, year=2041)

        assert first == "DS-2041-000001"
        assert second == "DS-2041-000002"
        assert third == "DS-2041-000003"

    def test_allocate_order_number_different_years(self, engine):
        """Test that different years have independent sequences."""
        year_a = allocate_order_number(engine, year=2042)
        year_b = allocate_order_number(engine, year=2043)

        assert year_a == "DS-2042-000001"
        assert year_b == "DS-2043-000001"

    def test_allocate_order_number_format(self, engine):
        """Test that order number format is DS-YYYY-NNNNNN."""
        order_number = allocate_order_number(engine, year=2044)

        # Format: DS-YYYY-NNNNNN (16 characters max)
        assert order_number.startswith("DS-")
        assert len(order_number) <= 30  # VARCHAR(30) limit
        parts = order_number.split("-")
        assert len(parts) == 3
        assert parts[0] == "DS"
        assert parts[1] == "2044"
        assert len(parts[2]) == 6
        assert parts[2].isdigit()

    def test_allocate_order_number_invalid_year(self, engine):
        """Test that invalid year raises ValueError."""
        with pytest.raises(ValueError, match="Year must be between"):
            allocate_order_number(engine, year=1999)

        with pytest.raises(ValueError, match="Year must be between"):
            allocate_order_number(engine, year=10000)

    def test_allocate_order_number_concurrent(self, engine):
        """Test that concurrent allocations do not produce duplicates.

        This test uses multiple database connections to simulate concurrent
        requests and verifies that each allocation returns a unique value.
        """
        import concurrent.futures

        year = 2045
        num_allocations = 10

        def allocate():
            return allocate_order_number(engine, year=year)

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=num_allocations
        ) as executor:
            futures = [executor.submit(allocate) for _ in range(num_allocations)]
            results = [f.result() for f in futures]

        # All results should be unique
        assert len(results) == len(set(results)), "Duplicate order numbers generated"

        # All results should be for the correct year
        for result in results:
            assert result.startswith(f"DS-{year}-")

        # Verify we got sequential values (1 through num_allocations)
        sequence_numbers = sorted(
            int(r.split("-")[2]) for r in results
        )
        assert sequence_numbers == list(range(1, num_allocations + 1))
