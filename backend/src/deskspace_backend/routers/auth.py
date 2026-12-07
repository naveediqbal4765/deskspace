"""Authentication router for DeskSpace backend.

Provides registration, login, and current-user endpoints.
Uses standard ``Authorization: Bearer <token>`` header for authentication.
"""

from fastapi import APIRouter, HTTPException, status

from deskspace_backend.core.security import create_access_token
from deskspace_backend.dependencies import CurrentUserDep, SessionDep
from deskspace_backend.schemas.auth import (
    LoginRequest,
    RegistrationRequest,
    UserResponse,
)
from deskspace_backend.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    session: SessionDep,
    data: RegistrationRequest,
) -> UserResponse:
    """Register a new customer account.

    Returns HTTP 201 with the created user on success.
    Returns HTTP 409 if the email is already registered.
    """
    try:
        user = auth_service.register_user(session, data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return UserResponse.from_user_model(user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_account(
    user: CurrentUserDep,
    session: SessionDep,
) -> None:
    """Deactivate the authenticated user's account."""
    user.is_active = False
    session.add(user)
    session.commit()


@router.post("/login")
def login(
    session: SessionDep,
    data: LoginRequest,
) -> dict[str, str]:
    """Authenticate a user and return a JWT access token.

    Returns HTTP 401 with a generic message for invalid credentials.
    The access token is returned in the JSON response body.
    """
    user = auth_service.authenticate_user(session, data.email, data.password)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.id)

    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
def get_current_user_info(user: CurrentUserDep) -> UserResponse:
    """Return the authenticated user's public profile.

    Requires a valid ``Authorization: Bearer <token>`` header.
    """
    return UserResponse.from_user_model(user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_account(
    user: CurrentUserDep,
    session: SessionDep,
) -> None:
    """Deactivate the authenticated user's account."""
    user.is_active = False
    session.add(user)
    session.commit()