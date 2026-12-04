
"""Product service for DeskSpace backend.

Encapsulates all product business logic: creation, retrieval,
partial updates, and activation/deactivation.
"""

import re
import unicodedata
import uuid

from sqlmodel import Session, select

from deskspace_backend.models.category import Category
from deskspace_backend.models.product import Product
from deskspace_backend.schemas.product import ProductCreate, ProductUpdate

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _generate_slug(name: str) -> str:
    """Generate a URL-friendly slug from a product name."""
    value = unicodedata.normalize("NFKD", name)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    return value.strip("-")


def _unique_slug(
    session: Session,
    base_slug: str,
    exclude_product_id: uuid.UUID | None = None,
) -> str:
    """Return a slug unique across all products, including inactive ones.

    Optionally excludes a product when generating a replacement slug
    during an update.
    """
    candidate = base_slug
    suffix_number = 2

    while True:
        statement = select(Product).where(Product.slug == candidate)

        if exclude_product_id is not None:
            statement = statement.where(Product.id != exclude_product_id)

        existing = session.exec(statement).first()

        if existing is None:
            return candidate

        suffix = f"-{suffix_number}"
        available_length = _SLUG_MAX_LENGTH - len(suffix)
        candidate = f"{base_slug[:available_length]}{suffix}"
        suffix_number += 1


def _verify_category_active(session: Session, category_id: uuid.UUID) -> None:
    """Verify that a category exists and is active.

    Raises:
        ValueError: If the category does not exist or is inactive.
    """
    statement = select(Category).where(Category.id == category_id)
    category = session.exec(statement).first()

    if category is None:
        raise ValueError(f"Category with ID '{category_id}' does not exist.")

    if not category.is_active:
        raise ValueError(
            f"Category with ID '{category_id}' is inactive. "
            "Products cannot be assigned to inactive categories."
        )


def _sku_exists(
    session: Session,
    sku: str,
    exclude_product_id: uuid.UUID | None = None,
) -> bool:
    """Check whether a SKU already exists, optionally excluding a product."""
    statement = select(Product).where(Product.sku == sku)

    if exclude_product_id is not None:
        statement = statement.where(Product.id != exclude_product_id)

    return session.exec(statement).first() is not None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

_SLUG_MAX_LENGTH = 220


def create_product(session: Session, data: ProductCreate) -> Product:
    """Create and persist a new product.

    The slug is generated from the product name and made unique.
    The referenced category must exist and be active.

    Raises:
        ValueError: If the SKU already exists or the category is invalid.
    """
    _verify_category_active(session, data.category_id)

    if _sku_exists(session, data.sku):
        raise ValueError(f"Product with SKU '{data.sku}' already exists.")

    base_slug = _generate_slug(data.name) or "product"
    base_slug = base_slug[:_SLUG_MAX_LENGTH]
    slug = _unique_slug(session, base_slug)

    product = Product(
        name=data.name,
        slug=slug,
        sku=data.sku,
        description=data.description,
        price=data.price,
        stock_quantity=data.stock_quantity,
        image_path=data.image_path,
        category_id=data.category_id,
    )

    try:
        session.add(product)
        session.commit()
        session.refresh(product)
    except Exception:
        session.rollback()
        raise

    return product


def list_products(
    session: Session,
    include_inactive: bool = False,
) -> list[Product]:
    """Return products, excluding inactive ones by default."""
    statement = select(Product)

    if not include_inactive:
        statement = statement.where(Product.is_active == True)  # noqa: E712

    return list(session.exec(statement).all())


def get_product_by_id(
    session: Session,
    product_id: uuid.UUID,
) -> Product | None:
    """Retrieve a product by UUID, including inactive products."""
    statement = select(Product).where(Product.id == product_id)
    return session.exec(statement).first()


def get_product_by_slug(
    session: Session,
    slug: str,
) -> Product | None:
    """Retrieve an active product by slug."""
    statement = select(Product).where(
        Product.slug == slug,
        Product.is_active == True,  # noqa: E712
    )
    return session.exec(statement).first()


def update_product(
    session: Session,
    product_id: uuid.UUID,
    data: ProductUpdate,
) -> Product | None:
    """Partially update an existing product.

    Only explicitly supplied fields are modified.
    The slug is regenerated when the name changes.
    Protected fields cannot be modified through this function.

    Raises:
        ValueError: If the SKU conflicts with another product or the
            new category does not exist or is inactive.

    Returns:
        The updated product, or None if it does not exist.
    """
    product = get_product_by_id(session, product_id)

    if product is None:
        return None

    update_fields = data.model_dump(exclude_unset=True)

    protected_fields = {
        "id",
        "slug",
        "created_at",
        "updated_at",
        "is_active",
    }

    for field in protected_fields:
        update_fields.pop(field, None)

    # Validate SKU only when it actually changes.
    if (
        "sku" in update_fields
        and update_fields["sku"] != product.sku
    ):
        if _sku_exists(
            session,
            update_fields["sku"],
            exclude_product_id=product_id,
        ):
            raise ValueError(
                f"Product with SKU '{update_fields['sku']}' already exists."
            )

    # Validate category only when it actually changes.
    if (
        "category_id" in update_fields
        and update_fields["category_id"] != product.category_id
    ):
        _verify_category_active(session, update_fields["category_id"])

    # Determine whether the product name is changing.
    name_changed = (
        "name" in update_fields
        and update_fields["name"] != product.name
    )

    for field, value in update_fields.items():
        setattr(product, field, value)

    # Regenerate the slug while excluding this product from collision checks.
    if name_changed:
        base_slug = _generate_slug(update_fields["name"]) or "product"
        base_slug = base_slug[:_SLUG_MAX_LENGTH]

        product.slug = _unique_slug(
            session,
            base_slug,
            exclude_product_id=product_id,
        )

    try:
        session.add(product)
        session.commit()
        session.refresh(product)
    except Exception:
        session.rollback()
        raise

    return product


def deactivate_product(
    session: Session,
    product_id: uuid.UUID,
) -> Product | None:
    """Soft-deactivate a product without physically deleting its row."""
    product = get_product_by_id(session, product_id)

    if product is None:
        return None

    product.is_active = False

    try:
        session.add(product)
        session.commit()
        session.refresh(product)
    except Exception:
        session.rollback()
        raise

    return product


def activate_product(
    session: Session,
    product_id: uuid.UUID,
) -> Product | None:
    """Reactivate an existing product."""
    product = get_product_by_id(session, product_id)

    if product is None:
        return None

    product.is_active = True

    try:
        session.add(product)
        session.commit()
        session.refresh(product)
    except Exception:
        session.rollback()
        raise

    return product


def list_products_by_category(
    session: Session,
    category_slug: str,
) -> list[Product]:
    """Return active products belonging to an active category.

    Looks up the category by its slug. If the category does not exist
    or is inactive, an empty list is returned. Only active products
    assigned to that category are included in the result.

    This function does not modify the database.

    Args:
        session: Database session.
        category_slug: The URL-friendly slug of the category.

    Returns:
        A list of active ``Product`` objects, or an empty list if the
        category is missing or inactive.
    """
    # Find the category by slug; must be active.
    category_statement = select(Category).where(
        Category.slug == category_slug,
        Category.is_active == True,  # noqa: E712
    )
    category = session.exec(category_statement).first()

    if category is None:
        return []

    # Return only active products for this category.
    product_statement = select(Product).where(
        Product.category_id == category.id,
        Product.is_active == True,  # noqa: E712
    )
    return list(session.exec(product_statement).all())
