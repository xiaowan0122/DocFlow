"""DocFlow FastAPI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.models.base import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables (dev convenience; use alembic in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="DocFlow API",
        version="1.0.0",
        description="智能文档翻译与内容提取服务",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    from app.routers import health, translation, ocr, extraction, document, config

    app.include_router(health.router, prefix="/api", tags=["health"])
    app.include_router(translation.router, prefix="/api/translation", tags=["translation"])
    app.include_router(ocr.router, prefix="/api/ocr", tags=["ocr"])
    app.include_router(extraction.router, prefix="/api/extraction", tags=["extraction"])
    app.include_router(document.router, prefix="/api/documents", tags=["documents"])
    app.include_router(config.router, prefix="/api/config", tags=["config"])

    return app
