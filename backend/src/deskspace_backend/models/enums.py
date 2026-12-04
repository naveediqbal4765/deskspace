"""Enum types for DeskSpace database models."""

import enum


class UserRole(str, enum.Enum):
    """User role enumeration.

    Values:
        customer: Regular customer role (default for public registration).
        admin: Administrator role (cannot be assigned via public registration).
    """

    customer = "customer"
    admin = "admin"