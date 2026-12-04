"""DeskSpace database models.

This module exposes all SQLModel models and enums used in the application.
Importing this module ensures all tables are registered with SQLModel.metadata.
"""

from deskspace_backend.models.address import Address
from deskspace_backend.models.auth_session import AuthSession
from deskspace_backend.models.category import Category
from deskspace_backend.models.enums import UserRole
from deskspace_backend.models.order import (
    Order,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
)
from deskspace_backend.models.order_item import OrderItem
from deskspace_backend.models.order_sequence import OrderSequence
from deskspace_backend.models.product import Product
from deskspace_backend.models.store_setting import StoreSetting
from deskspace_backend.models.user import User

__all__ = [
    "UserRole",
    "User",
    "Category",
    "Product",
    "Address",
    "Order",
    "OrderStatus",
    "PaymentMethod",
    "PaymentStatus",
    "OrderItem",
    "AuthSession",
    "StoreSetting",
    "OrderSequence",
]
