"""Health check endpoints for DeskSpace backend.

Provides liveness and readiness probes for monitoring and orchestration.
"""

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlmodel import text

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def liveness() -> dict[str, str]:
    """Liveness probe.

    Returns 200 if the application is running.
    Does not check external dependencies.
    """
    return {"status": "ok"}


@router.get("/ready")
async def readiness(request: Request) -> JSONResponse:
    """Readiness probe.

    Checks PostgreSQL and Redis connectivity.
    Returns 503 if any required dependency is unavailable.
    """
    from deskspace_backend.database import engine

    checks: dict[str, str] = {}
    all_healthy = True

    # Check PostgreSQL
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        checks["postgresql"] = "ok"
    except Exception:
        logger.exception("PostgreSQL health check failed")
        checks["postgresql"] = "unavailable"
        all_healthy = False

    # Check Redis
    redis_client = getattr(request.app.state, "redis", None)
    if redis_client is not None:
        try:
            await redis_client.ping()
            checks["redis"] = "ok"
        except Exception:
            logger.exception("Redis health check failed")
            checks["redis"] = "unavailable"
            all_healthy = False
    else:
        checks["redis"] = "unavailable"
        all_healthy = False

    status_code = 200 if all_healthy else 503
    status = "ok" if all_healthy else "degraded"

    return JSONResponse(
        status_code=status_code,
        content={"status": status, "checks": checks},
    )