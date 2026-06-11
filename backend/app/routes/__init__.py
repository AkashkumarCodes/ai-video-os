"""API routes package."""

from app.routes.health import router as health_router
from app.routes.system import router as system_router
from app.routes.projects import router as projects_router
from app.routes.assets import router as assets_router
from app.routes.jobs import router as jobs_router

__all__ = [
    "health_router",
    "system_router",
    "projects_router",
    "assets_router",
    "jobs_router",
]
