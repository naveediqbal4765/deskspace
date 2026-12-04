"""Category service for DeskSpace backend.

Encapsulates all category business logic: creation, retrieval,
partial updates, and activation/deactivation.
"""

import re
import unicodedata
import uuid

from sqlmodel import Session, func, select

from deskspace_backend.models.category import Category
from deskspace_backend.schemas.category import (
    CategoryCreate,
    CategoryUpdate,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _generate_slug(name: str) -> str:
    """Generate a URL-friendly slug from a category name.

    Steps:
        1. Normalize unicode to ASCII (strip accents).
        2. Lowercase the string.
        3. Replace non-alphanumeric characters with hyphens.
        4. Collapse consecutive hyphens and strip leading/trailing hyphens.
    """
    value = unicodedata.normalize("NFKD", name)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    return value.strip("-")


def _unique_slug(session: Session, base_slug: str) -> str:
    """Return a slug that is unique across the categories table.

    If *base_slug* already exists, appends ``-2``, ``-3``, … until a
    free slug is found.
    """
    candidate = base_slug
    suffix = 2
    while True:
        statement = select(Category).where(Category.slug == candidate)
        existing = session.exec(statement).first()
        if existing is None:
            return candidate
        candidate = f"{base_slug}-{suffix}"
        suffix += 1


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

_SLUG_MAX_LENGTH = 100
# Reserve characters for the uniqueness suffix ("-2", "-3", …).
# Allows suffixes up to -99999 while keeping total length ≤ 100.
_SLUG_SUFFIX_RESERVE = 6


def create_category(session: Session, data: CategoryCreate) -> Category:
    """Create and persist a new category.

    The slug is auto-generated from *data.name* and made unique when
    necessary.

    Raises:
        ValueError: If a category with the same name already exists.
    """
    # Reject duplicate names (case-insensitive).
    statement = select(Category).where(
        func.lower(Category.name) == data.name.lower(),
    )
    if session.exec(statement).first() is not None:
        raise ValueError(f"Category with name '{data.name}' already exists.")

    base_slug = _generate_slug(data.name)
    if not base_slug:
        base_slug = "category"
    # Truncate base slug to leave room for the uniqueness suffix.
    base_slug = base_slug[: _SLUG_MAX_LENGTH - _SLUG_SUFFIX_RESERVE]
    slug = _unique_slug(session, base_slug)

    category = Category(
        name=data.name,
        slug=slug,
        description=data.description,
    )

    try:
        session.add(category)
        session.commit()
        session.refresh(category)
    except Exception:
        session.rollback()
        raise

    return category


def list_categories(
    session: Session,
    include_inactive: bool = False,
) -> list[Category]:
    """Return a list of categories.

    Args:
        session: Database session.
        include_inactive: When ``True`` return all categories;
            otherwise return only active ones.
    """
    statement = select(Category)
    if not include_inactive:
        statement = statement.where(Category.is_active == True)  # noqa: E712
    return list(session.exec(statement).all())


def get_category_by_id(
    session: Session,
    category_id: uuid.UUID,
) -> Category | None:
    """Retrieve a category by UUID (including inactive ones).

    Returns ``None`` if no category matches.
    """
    statement = select(Category).where(Category.id == category_id)
    return session.exec(statement).first()


def get_category_by_slug(
    session: Session,
    slug: str,
) -> Category | None:
    """Retrieve an active category by slug.

    Returns ``None`` if no active category matches.
    """
    statement = select(Category).where(
        Category.slug == slug,
        Category.is_active == True,  # noqa: E712
    )
    return session.exec(statement).first()


def update_category(
    session: Session,
    category_id: uuid.UUID,
    data: CategoryUpdate,
) -> Category | None:
    """Partially update an existing category.

    Only the fields explicitly provided in *data* are modified.
    The slug is **not** regenerated when the name changes.

    Raises:
        ValueError: If the new name conflicts with another category.

    Returns:
        The updated ``Category``, or ``None`` if not found.
    """
    category = get_category_by_id(session, category_id)
    if category is None:
        return None

    update_fields = data.model_dump(exclude_unset=True)

    # Reject explicit null name.
    if "name" in update_fields and update_fields["name"] is None:
        raise ValueError("Category name must not be null.")

    # Reject duplicate names (case-insensitive, excluding the category itself).
    if (
        "name" in update_fields
        and update_fields["name"] is not None
        and update_fields["name"].lower() != category.name.lower()
    ):
        statement = select(Category).where(
            func.lower(Category.name) == update_fields["name"].lower(),
            Category.id != category_id,
        )
        if session.exec(statement).first() is not None:
            raise ValueError(
                f"Category with name '{update_fields['name']}' already exists."
            )

    for field, value in update_fields.items():
        setattr(category, field, value)

    try:
        session.add(category)
        session.commit()
        session.refresh(category)
    except Exception:
        session.rollback()
        raise

    return category


def deactivate_category(
    session: Session,
    category_id: uuid.UUID,
) -> Category | None:
    """Soft-deactivate a category (set ``is_active=False``).

    Returns ``None`` if the category does not exist.
    """
    category = get_category_by_id(session, category_id)
    if category is None:
        return None

    category.is_active = False

    try:
        session.add(category)
        session.commit()
        session.refresh(category)
    except Exception:
        session.rollback()
        raise

    return category


def activate_category(
    session: Session,
    category_id: uuid.UUID,
) -> Category | None:
    """Reactivate a category (set ``is_active=True``).

    Returns ``None`` if the category does not exist.
    """
    category = get_category_by_id(session, category_id)
    if category is None:
        return None

    category.is_active = True

    try:
        session.add(category)
        session.commit()
        session.refresh(category)
    except Exception:
        session.rollback()
        raise

    return category