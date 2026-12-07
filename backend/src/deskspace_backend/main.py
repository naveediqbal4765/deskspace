
"""FastAPI application entry point for DeskSpace backend."""

import logging
import time
from collections.abc import AsyncIterator, MutableMapping
from contextlib import asynccontextmanager
from typing import Any

import redis.asyncio as aioredis
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.types import ASGIApp, Receive, Scope, Send

from deskspace_backend.core.config import configure_logging, settings
from deskspace_backend.routers import auth, categories, products
from deskspace_backend.routers.admin import categories as admin_categories
from deskspace_backend.routers.admin import customers as admin_customers
from deskspace_backend.routers.admin import orders as admin_orders
from deskspace_backend.routers.admin import products as admin_products
from deskspace_backend.routers.customer import cart as customer_cart
from deskspace_backend.routers.customer import orders as customer_orders

configure_logging(debug=settings.debug)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage the application-scoped Redis client."""
    redis_client = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    app.state.redis = redis_client
    logger.info("Redis client created")

    yield

    await redis_client.aclose()
    logger.info("Redis client closed")


app = FastAPI(
    title=settings.app_name,
    description=settings.app_description,
    debug=settings.debug,
    lifespan=lifespan,
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


class RequestLoggingMiddleware:
    """Log HTTP method, path, status code, and request duration."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope["method"]
        path = scope["path"]
        start_time = time.perf_counter()
        status_code = 500

        async def send_wrapper(
            message: MutableMapping[str, Any],
        ) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            logger.error("Exception during %s %s", method, path)
            raise
        finally:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.info(
                "%s %s %d %.2fms",
                method,
                path,
                status_code,
                duration_ms,
            )


app.add_middleware(RequestLoggingMiddleware)


# Exception handlers
@app.exception_handler(IntegrityError)
async def integrity_error_handler(
    request: Request,
    exc: IntegrityError,
) -> JSONResponse:
    """Handle database integrity errors."""
    logger.warning(
        "Integrity error on %s %s",
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=409,
        content={"detail": "A record with this information already exists."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected exceptions."""
    logger.exception(
        "Unhandled exception on %s %s",
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )


# Register application routers directly

# Public endpoints
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(products.router)

# Customer endpoints
app.include_router(customer_orders.router, prefix="/customer")
app.include_router(customer_cart.router, prefix="/customer")

# Admin endpoints
app.include_router(admin_categories.router, prefix="/admin")
app.include_router(admin_customers.router, prefix="/admin")
app.include_router(admin_orders.router, prefix="/admin")
app.include_router(admin_products.router, prefix="/admin")


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "status": "running",
        "docs": "/docs",
    }
