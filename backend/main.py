"""FastAPI application entrypoint for Smart Campus AI Monitoring System."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api import alerts, auth, cameras, dashboard, departments, detections, persons
from backend.config import get_settings
from backend.services.face_detection_service import get_face_detection_service
from backend.services.firebase_service import get_firebase_service
from backend.services.seed_service import ensure_seed_data
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize Firebase, seed development data, and verify AI readiness on startup."""
    settings = get_settings()
    logger.info("Starting %s v%s (env=%s)", settings.app_name, settings.app_version, settings.app_env)
    get_firebase_service()
    ensure_seed_data()
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Application factory creating configured FastAPI app."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI-Based Smart College Campus Monitoring and Department-Wise Security Notification System",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred. Check backend logs for details."},
        )

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    async def root_status() -> Dict[str, str]:
        """Root health endpoint for cloud platform probes (Render, Hugging Face, etc.)."""
        return {"status": "ok", "service": settings.app_name}

    @app.get("/health", tags=["Health"])
    async def health_check() -> Dict[str, Any]:
        """System health check reporting Firebase and AI readiness without secrets."""
        fb_status = get_firebase_service().health_check()
        ai_ready = get_face_detection_service().is_ready
        return {
            "status": "ok",
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
            "database": fb_status,
            "ai_detector_ready": ai_ready,
        }

    app.include_router(auth.router)
    app.include_router(persons.router)
    app.include_router(departments.router)
    app.include_router(cameras.router)
    app.include_router(detections.router)
    app.include_router(alerts.router)
    app.include_router(dashboard.router)

    return app


app = create_app()
