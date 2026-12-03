"""FastAPI application factory, lifecycle, CORS, rate limiting, and static PWA serving."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.ai.base import AIProvider
from app.ai.factory import create_ai_provider
from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager
from app.core.rate_limit import SlidingWindowRateLimiter
from app.db import models as _models  # noqa: F401 - ensures ORM tables are registered
from app.services.analysis_service import AnalysisService


def create_app(
    settings: Settings | None = None,
    ai_provider: AIProvider | None = None,
) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    db_manager = DatabaseManager(resolved_settings.database_url)
    resolved_ai = ai_provider or create_ai_provider(resolved_settings)
    analysis_service = AnalysisService(db_manager, resolved_ai)
    auth_rate_limiter = SlidingWindowRateLimiter(
        max_requests=resolved_settings.auth_rate_limit_max_requests,
        window_seconds=resolved_settings.auth_rate_limit_window_seconds,
        enabled=resolved_settings.app_env != "test",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await db_manager.create_tables()
        try:
            yield
        finally:
            await analysis_service.shutdown()
            await db_manager.dispose()

    app = FastAPI(
        title=resolved_settings.app_name,
        version="0.2.0",
        lifespan=lifespan,
    )

    app.state.settings = resolved_settings
    app.state.db_manager = db_manager
    app.state.ai_provider = resolved_ai
    app.state.analysis_service = analysis_service
    app.state.auth_rate_limiter = auth_rate_limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "ai_provider": resolved_ai.name,
            "env": resolved_settings.app_env,
        }

    app.include_router(api_v1_router)

    # Serve built React/Vite PWA when present (single-port self-hosting)
    dist_dir = resolved_settings.frontend_dist_dir.resolve()
    if dist_dir.is_dir() and (dist_dir / "index.html").is_file():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str) -> FileResponse:
            # Never mask unmatched /api/* routes with index.html
            if full_path == "api" or full_path.startswith("api/"):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="API endpoint not found.",
                )
            if full_path:
                candidate = (dist_dir / full_path).resolve()
                if candidate.is_relative_to(dist_dir) and candidate.is_file():
                    return FileResponse(candidate)
            return FileResponse(dist_dir / "index.html")

    return app


app = create_app()
