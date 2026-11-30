"""CareVaani FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
import app.database as database
from app.database import Base, check_db_connection, engine
import app.models  # noqa: F401 - ensure all models are registered
from app.engine.actions.emergency_actions import (
    call_emergency_contact,
    notify_family_call_request,
)
from app.engine.speech import (
    ProactiveEngine,
    SpeechEngine,
    SpeechSettings,
    build_stt,
    build_tts,
)
from app.models.user import User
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
    voice_routes,
)
from app.scheduler.reminder_scheduler import start_scheduler, stop_scheduler
from app.schemas.emergency import EmergencyTriggerRequest
from app.schemas.voice import AssistantMessageRequest
from app.services import emergency_service
from app.services.audit_service import record_audit
from app.services.demo_assistant_service import DemoAssistantService

settings = get_settings()

# Resolve frontend directory both locally (../../frontend) and in Docker (/app/frontend)
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_CANDIDATE_FRONTEND_DIRS = [
    _BACKEND_DIR.parent / "frontend",
    _BACKEND_DIR / "frontend",
]
FRONTEND_DIR = next((p for p in _CANDIDATE_FRONTEND_DIRS if p.exists()), None)

_LANG_BCP47_MAP = {
    "hi": "hi-IN",
    "mr": "mr-IN",
    "en": "en-IN",
}


def _to_bcp47(lang: str) -> str:
    short = (lang or "en").split("-")[0].lower().strip()
    return _LANG_BCP47_MAP.get(short, "en-IN")


def _sync_db_to_proactive(_proactive: ProactiveEngine) -> None:
    """Populate ProactiveEngine with active elder medicines, appointments, and family contact names."""
    from app.services.proactive_sync import sync_user_proactive

    db = database.SessionLocal()
    try:
        elders = db.query(User).filter(User.role == "elder", User.is_active.is_(True)).all()
        for elder in elders:
            sync_user_proactive(db, elder.id)
    except Exception:
        pass
    finally:
        db.close()


def build_carevaani_speech_engine() -> tuple[SpeechEngine, ProactiveEngine]:
    """Build SpeechEngine & ProactiveEngine connected to CareVaani's DB services."""
    speech_settings = SpeechSettings()
    proactive = ProactiveEngine(speech_settings)

    def brain(user_id: str, text: str, language: str):
        db = database.SessionLocal()
        try:
            user = None
            if str(user_id).isdigit():
                user = db.query(User).filter(User.id == int(user_id)).first()
            if user is None:
                return (
                    "ठीक है। मैं आपकी बात समझ गई।"
                    if language == "hi"
                    else "Okay, I heard you clearly. How else can I help you today?"
                )
            res = DemoAssistantService.process_message(
                db,
                user,
                AssistantMessageRequest(text=text, language=_to_bcp47(language)),
            )
            return {"text": res.reply_text, "emergency": res.is_emergency}
        finally:
            db.close()

    async def on_emergency(user_id: str, text: str) -> None:
        await call_emergency_contact(
            user_id,
            reason=f"Voice Emergency triggered: {text}",
            trigger_phrase=emergency_service.detect_basic_emergency_phrase(text),
        )

    async def on_call_family(user_id: str) -> None:
        await notify_family_call_request(user_id)

    speech_engine = SpeechEngine(
        stt=build_stt(speech_settings),
        tts=build_tts(speech_settings),
        brain=brain,
        settings=speech_settings,
        proactive=proactive,
        emergency_detector=lambda txt: emergency_service.detect_basic_emergency_phrase(txt) is not None,
        on_emergency=on_emergency,
        on_call_family=on_call_family,
    )
    return speech_engine, proactive


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema, SpeechEngine, ProactiveEngine, and APScheduler."""
    Base.metadata.create_all(bind=engine)
    speech_engine, proactive = build_carevaani_speech_engine()
    voice_routes.set_engine(speech_engine)

    if settings.enable_scheduler:
        _sync_db_to_proactive(proactive)
        proactive.start()
        start_scheduler()
    try:
        yield
    finally:
        await proactive.stop()
        if settings.enable_scheduler:
            stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    description="CareVaani — Voice-First Elderly Care Companion API with SpeechEngine.",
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


@app.middleware("http")
async def add_frontend_no_cache_headers(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.startswith(("/css/", "/js/")):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response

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
app.include_router(voice_routes.router)
app.include_router(health.router)


@app.get("/health", tags=["System"])
def health_check():
    """Health check endpoint verifying API, DB connectivity, and SpeechEngine status."""
    db_ok = check_db_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": "carevaani-backend",
        "database": "connected" if db_ok else "unreachable",
        "speech_engine": "initialized" if voice_routes._engine is not None else "uninitialized",
        "assistant_mode": "speech_engine_with_demo_brain",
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
