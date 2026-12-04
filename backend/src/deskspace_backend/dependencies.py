"""Reusable FastAPI dependencies for DeskSpace backend."""

from typing import Annotated

from fastapi import Depends
from sqlmodel import Session

from deskspace_backend.database import get_session

# Injects a database session into route handlers.
# The session is automatically closed after the request completes.
SessionDep = Annotated[Session, Depends(get_session)]