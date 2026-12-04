"""PostgreSQL tests for DeskSpace database models."""

import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import Enum, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, SQLModel

from deskspace_backend.core.config import settings
from deskspace_backend.models import Category, Product, User, UserRole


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
            connection.execute(
                text(f'CREATE SCHEMA "{schema_name}"')
            )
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

    constraint_names = {
        constraint["name"] for constraint in constraints
    }

    assert "ck_users_email_lowercase" in constraint_names


def test_user_functional_unique_email_index_exists(engine):
    result = engine.connect().execute(
        text(
            """
            SELECT indexdef
            FROM pg_indexes
            WHERE schemaname = current_schema()
              AND tablename = 'users'
              AND indexname = 'uq_users_email_lower'
            """
        )
    ).scalar_one_or_none()

    assert result is not None
    assert "UNIQUE INDEX" in result.upper()
    assert "LOWER(" in result.upper()
    assert "EMAIL" in result.upper()


def test_user_role_uses_postgresql_enum(engine):
    role_type = User.__table__.c.role.type

    assert isinstance(role_type, Enum)
    assert role_type.native_enum is True

    result = engine.connect().execute(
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
    ).scalars().all()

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
        tuple(constraint["column_names"])
        for constraint in constraints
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


def _create_category(session, name="Test Category", slug="test-category"):
    """Helper to create a category for product tests."""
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
    category = _create_category(session, name="Defaults Cat", slug="defaults-cat")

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
    category = _create_category(session, name="Precision Cat", slug="precision-cat")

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
    category = _create_category(session, name="Neg Price Cat", slug="neg-price-cat")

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
    category = _create_category(session, name="Zero Stock Cat", slug="zero-stock-cat")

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
    category = _create_category(session, name="Inactive Cat", slug="inactive-cat")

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

    constraint_names = {
        constraint["name"] for constraint in constraints
    }

    assert "ck_products_price_positive" in constraint_names
    assert "ck_products_stock_quantity_not_negative" in constraint_names


def test_product_category_id_index_exists(engine):
    indexes = inspect(engine).get_indexes("products")

    index_names = {index["name"] for index in indexes}

    assert "ix_products_category_id" in index_names


def test_product_sku_and_slug_have_unique_constraints(engine):
    constraints = inspect(engine).get_unique_constraints("products")

    unique_columns = {
        tuple(constraint["column_names"])
        for constraint in constraints
    }

    assert ("sku",) in unique_columns
    assert ("slug",) in unique_columns


def test_product_category_on_delete_restrict(session):
    category = _create_category(session, name="Restrict Cat", slug="restrict-cat")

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
