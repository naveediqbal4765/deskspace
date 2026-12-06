"""Reusable FastAPI dependencies for DeskSpace backend."""

import uuid
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from deskspace_backend.core.security import get_token_subject
from deskspace_backend.database import get_session
from deskspace_backend.models.enums import UserRole
from deskspace_backend.models.user import User

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# HTTP Bearer scheme for extracting the token from the Authorization header.
# Swagger UI will show a simple token input field in the Authorize popup.
bearer_scheme = HTTPBearer()

# ---------------------------------------------------------------------------
# Database session dependency
# ---------------------------------------------------------------------------

# Injects a database session into route handlers.
# The session is automatically closed after the request completes.
SessionDep = Annotated[Session, Depends(get_session)]

# ---------------------------------------------------------------------------
# Authentication dependencies
# ---------------------------------------------------------------------------


def get_current_user(
    session: SessionDep,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> User:
    """Resolve the authenticated user from the Bearer token.

    Extracts the JWT from the ``Authorization: Bearer <token>`` header,
    validates it via ``get_token_subject``, and fetches the corresponding
    active ``User`` from the database.

    Raises:
        HTTPException(401): When the token is missing, invalid, expired,
            or the user does not exist / is inactive.
    """
    token = credentials.credentials
    user_id: uuid.UUID | None = get_token_subject(token)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    statement = select(User).where(User.id == user_id)
    user = session.exec(statement).first()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def get_current_customer(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Require an authenticated user with ``UserRole.customer``.

    Raises:
        HTTPException(403): When the authenticated user is not a customer.
    """
    if user.role != UserRole.customer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customer access required.",
        )
    return user


def get_current_admin(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Require an authenticated user with ``UserRole.admin``.

    Raises:
        HTTPException(403): When the authenticated user is not an admin.
    """
    if user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )
    return user


# ---------------------------------------------------------------------------
# Annotated dependency aliases
# ---------------------------------------------------------------------------

# Injects the currently authenticated user (any active role).
CurrentUserDep = Annotated[User, Depends(get_current_user)]

# Injects the authenticated user, restricted to customers only.
CurrentCustomerDep = Annotated[User, Depends(get_current_customer)]

# Injects the authenticated user, restricted to admins only.
CurrentAdminDep = Annotated[User, Depends(get_current_admin)]