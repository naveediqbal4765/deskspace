"""Database engine and session management for DeskSpace backend."""

from collections.abc import Generator

from sqlmodel import Session, create_engine

from deskspace_backend.core.config import settings

engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
)


def get_session() -> Generator[Session]:
    """Yield a database session for dependency injection.

    The caller (service layer) is responsible for explicit
    commit and rollback. This function only manages session
    lifecycle (open and close).
    """
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()
