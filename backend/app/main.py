from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.api import assistant_routes, crm_routes, data_management_routes, insights_routes, ops_routes, portal_routes
from app.core.config import settings
from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine, ensure_schema_compatibility

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("apna_ghar_mitra")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate_production_security()
    Base.metadata.create_all(bind=engine)
    ensure_schema_compatibility(engine)
    db = SessionLocal()
    try:
        res = seed_database(db, force_reset=False)
        logger.info("Database initialization check: %s", res)
    finally:
        db.close()
    if settings.ENABLE_NEURAL_TTS and settings.TTS_PRELOAD_ON_STARTUP:
        from app.services.kokoro_tts_service import warmup_tts
        logger.info("Kokoro neural TTS warmup result: %s", warmup_tts())
    yield


app = FastAPI(
    title="Apna Ghar Mitra API",
    description="Voice-First Real Estate Business Partner API (Demo data is fictional)",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled backend error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


app.include_router(insights_routes.router, prefix="/api")
app.include_router(crm_routes.router, prefix="/api")
app.include_router(ops_routes.router, prefix="/api")
app.include_router(assistant_routes.router, prefix="/api")
app.include_router(data_management_routes.router, prefix="/api")
app.include_router(portal_routes.router, prefix="/api")

uploads_path = Path(__file__).resolve().parent.parent / "data" / "uploads"
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")


@app.get("/", tags=["System"])
def root():
    return {
        "app": settings.APP_NAME,
        "tagline": "Your Voice-First Real Estate Business Partner",
        "docs": "/docs",
        "health": "/api/health",
    }
