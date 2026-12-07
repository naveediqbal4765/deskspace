"""Admin customer management endpoints for DeskSpace."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import select

from deskspace_backend.dependencies import SessionDep, get_current_admin
from deskspace_backend.models.enums import UserRole
from deskspace_backend.models.user import User

router = APIRouter(
    prefix="/customers",
    tags=["admin-customers"],
    dependencies=[Depends(get_current_admin)],
)


class CustomerAdminResponse(BaseModel):
    """Admin response schema for customer accounts."""

    id: uuid.UUID
    first_name: str
    last_name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime


@router.get("", response_model=list[CustomerAdminResponse])
def list_customers(session: SessionDep) -> list[User]:
    """Return all customer accounts ordered by newest first."""
    statement = (
        select(User)
        .where(User.role == UserRole.customer)
        .order_by(User.created_at.desc())  # type: ignore[attr-defined]
    )
    return list(session.exec(statement).all())


@router.delete("/{customer_id}", response_model=CustomerAdminResponse)
def deactivate_customer(
    customer_id: uuid.UUID,
    session: SessionDep,
) -> User:
    """Soft-deactivate a customer account."""
    user = session.get(User, customer_id)
    if user is None or user.role != UserRole.customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found.",
        )
    user.is_active = False
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.patch("/{customer_id}/activate", response_model=CustomerAdminResponse)
def activate_customer(
    customer_id: uuid.UUID,
    session: SessionDep,
) -> User:
    """Reactivate a customer account."""
    user = session.get(User, customer_id)
    if user is None or user.role != UserRole.customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found.",
        )
    user.is_active = True
    session.add(user)
    session.commit()
    session.refresh(user)
    return user
