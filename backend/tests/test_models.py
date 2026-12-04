"""PostgreSQL tests for DeskSpace User and Category models.

Each test run uses a uniquely named PostgreSQL schema. This isolates the
tests from the application's tables and avoids modifying other databases
or schemas.
"""

import time
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import Enum, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, SQLModel

from deskspace_backend.core.config import settings
from deskspace_backend.models import Category, User, UserRole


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