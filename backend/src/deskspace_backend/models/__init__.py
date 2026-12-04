"""DeskSpace database models.

This module exposes all SQLModel models and enums used in the application.
Importing this module ensures all tables are registered with SQLModel.metadata.
"""

from deskspace_backend.models.enums import UserRole
from deskspace_backend.models.user import User
from deskspace_backend.models.category import Category
from deskspace_backend.models.product import Product

__all__ = [
    "UserRole",
    "User",
    "Category",
    "Product",
]
