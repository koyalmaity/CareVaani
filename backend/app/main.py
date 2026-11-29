"""CareVaani FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, check_db_connection, engine
import app.models  # noqa: F401 - ensure all models are registered
from app.routers import (
    appointments,
    auth,
    emergency,
    family,
    health,
    history,
    medicines,
    tasks,
    users,
    voice,
)
from app.scheduler.reminder_scheduler import start_scheduler, stop_scheduler

settings = get_settings()

# Resolve frontend directory both locally (../../frontend) and in Docker (/app/frontend)
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_CANDIDATE_FRONTEND_DIRS = [
    _BACKEND_DIR.parent / "frontend",
    _BACKEND_DIR / "frontend",
]
FRONTEND_DIR = next((p for p in _CANDIDATE_FRONTEND_DIRS if p.exists()), None)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and reminder scheduler cleanly."""
    Base.metadata.create_all(bind=engine)
    if settings.enable_scheduler:
        start_scheduler()
    try:
        yield
    finally:
        if settings.enable_scheduler:
            stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    description="CareVaani — Voice-First Elderly Care Companion API (Engine intentionally left for user implementation).",
    version=settings.version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(medicines.router)
app.include_router(tasks.router)
app.include_router(appointments.router)
app.include_router(emergency.router)
app.include_router(family.router)
app.include_router(history.router)
app.include_router(voice.router)
app.include_router(health.router)


@app.get("/health", tags=["System"])
def health_check():
    """Health check endpoint verifying API and database connectivity."""
    db_ok = check_db_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": "carevaani-backend",
        "database": "connected" if db_ok else "unreachable",
        "intelligence_engine": "placeholder_empty_awaiting_user_implementation",
        "assistant_mode": "demo_assistant",
    }


if FRONTEND_DIR is not None:
    for subdir in ("css", "js", "assets"):
        subpath = FRONTEND_DIR / subdir
        if subpath.exists():
            app.mount(f"/{subdir}", StaticFiles(directory=str(subpath)), name=subdir)

    @app.get("/", include_in_schema=False)
    def serve_frontend_index():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
else:

    @app.get("/", include_in_schema=False)
    def root_fallback():
        return {
            "app": settings.app_name,
            "tagline": settings.app_tagline,
            "docs": "/docs",
            "health": "/health",
        }

