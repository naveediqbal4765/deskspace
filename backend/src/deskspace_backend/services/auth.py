"""Authentication service for DeskSpace backend.

Encapsulates user registration and authentication business logic.
"""

from sqlmodel import Session, select

from deskspace_backend.core.security import hash_password, verify_password
from deskspace_backend.models.enums import UserRole
from deskspace_backend.models.user import User
from deskspace_backend.schemas.auth import RegistrationRequest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# A dummy hash used for timing-safe authentication when the user does not
# exist.  This prevents attackers from enumerating valid emails based on
# response-time differences.
_DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$"
    "AAAAAAAAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
)


def _normalize_email(email: str) -> str:
    """Normalize an email address by stripping whitespace and lowercasing."""
    return email.strip().lower()


def _split_full_name(name: str) -> tuple[str, str]:
    """Split a full name into first_name and last_name.

    The first whitespace-delimited token becomes *first_name*; everything
    after it becomes *last_name*.  If only one token is provided it is
    used as *first_name* and *last_name* defaults to an empty string.
    """
    parts = name.split(maxsplit=1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ""
    return first_name, last_name


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def register_user(session: Session, data: RegistrationRequest) -> User:
    """Register a new customer account.

    Creates a ``User`` with ``UserRole.customer``.  The submitted full
    name is split into *first_name* and *last_name*.  The password is
    hashed with Argon2 before storage.

    Args:
        session: Database session.
        data: Validated registration request payload.

    Returns:
        The newly created and persisted ``User`` instance.

    Raises:
        ValueError: If a user with the same email already exists.
    """
    email = _normalize_email(data.email)

    # Reject duplicate emails (case-insensitive; the schema already
    # lowercases, but we normalize again for safety).
    statement = select(User).where(User.email == email)
    if session.exec(statement).first() is not None:
        raise ValueError(f"User with email '{email}' already exists.")

    first_name, last_name = _split_full_name(data.name)

    user = User(
        email=email,
        password_hash=hash_password(data.password),
        first_name=first_name,
        last_name=last_name,
        role=UserRole.customer,
    )

    try:
        session.add(user)
        session.commit()
        session.refresh(user)
    except Exception:
        session.rollback()
        raise

    return user


def authenticate_user(
    session: Session,
    email: str,
    password: str,
) -> User | None:
    """Authenticate a user by email and password.

    Performs a constant-time password verification even when the user
    does not exist, to mitigate timing-based email enumeration.

    Args:
        session: Database session.
        email: The email address to look up (will be normalized).
        password: The plaintext password to verify.

    Returns:
        The ``User`` instance on success, or ``None`` when the
        credentials are invalid.
    """
    email = _normalize_email(email)

    statement = select(User).where(User.email == email)
    user = session.exec(statement).first()

    if user is None:
        # Run a dummy verification so the response time is comparable
        # to a real check, reducing timing-based email enumeration.
        verify_password(password, _DUMMY_PASSWORD_HASH)
        return None

    if not verify_password(password, user.password_hash):
        return None

    return user