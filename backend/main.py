"""AI Video OS — FastAPI application entry point."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.database import AsyncSessionLocal, init_db
from app.exceptions import register_exception_handlers
from app.logging_config import setup_logging
from app.queue import WorkerManager
from app.routes.health import router as health_router
from app.routes.system import router as system_router
from app.routes.projects import router as projects_router
from app.routes.assets import router as assets_router
from app.routes.jobs import router as jobs_router
from app.routes.channels import router as channels_router
from app.routes.videos import router as videos_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    setup_logging(config.LOG_LEVEL)
    await init_db()

    manager = WorkerManager(AsyncSessionLocal, config.JOB_WORKER_COUNT)
    await manager.start()
    await manager.recover_pending_jobs()
    app.state.queue = manager

    yield

    await manager.stop()


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Video OS",
        description="Creator Intelligence Platform — foundation API",
        version=config.APP_VERSION,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(system_router)
    app.include_router(projects_router)
    app.include_router(assets_router)
    app.include_router(jobs_router)
    app.include_router(channels_router)
    app.include_router(videos_router)

    return app


app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=config.SERVER_HOST,
        port=config.SERVER_PORT,
        reload=config.DEBUG_MODE,
    )
