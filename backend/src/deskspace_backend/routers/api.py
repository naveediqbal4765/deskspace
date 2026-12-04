"""Central API router for DeskSpace backend.

All versioned API endpoints are registered under /api/v1.
"""

from fastapi import APIRouter

from deskspace_backend.routers import categories, products

router = APIRouter(prefix="/api/v1")

router.include_router(categories.router)
router.include_router(products.router)
