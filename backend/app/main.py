import warnings

# Suppress harmless urllib3/chardet mismatch warnings from requests
warnings.filterwarnings("ignore", message="urllib3.*or chardet.*doesn't match a supported version")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_db

# Import active API Routers
from app.api.v1.auth import router as auth_router
from app.api.v1.media import router as media_router
from app.api.v1.matches import router as matches_router
from app.api.v1.assets import router as assets_router
from app.api.v1.blockchain import router as blockchain_router
from app.api.v1.verify import router as verify_router

# Initialize DB on load
init_db()

app = FastAPI(
    title=f"{settings.APP_NAME} Digital Trust & Provenance API",
    description="AI Content Detection, Ed25519 Digital Authorship, Copy Matching, and Blockchain Provenance",
    version="2.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
def health_check():
    """System health check endpoint."""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database_backend": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
        "ml_enabled": settings.ENABLE_ML_MODELS,
        "sightengine_configured": bool(settings.SIGHTENGINE_API_USER and settings.SIGHTENGINE_API_SECRET),
        "blockchain_enabled": settings.BLOCKCHAIN_ENABLED,
        "ed25519_ready": True,
        "ai_image_model": (
            "Sightengine (genai)"
            if (settings.SIGHTENGINE_API_USER and settings.SIGHTENGINE_API_SECRET)
            else settings.AI_IMAGE_MODEL_ID
        ),
        "ai_text_model": settings.AI_TEXT_MODEL_ID,
    }


api_prefix = "/api/v1"
app.include_router(auth_router, prefix=api_prefix)
app.include_router(media_router, prefix=api_prefix)
app.include_router(matches_router, prefix=api_prefix)
app.include_router(assets_router, prefix=api_prefix)
app.include_router(blockchain_router, prefix=api_prefix)
app.include_router(verify_router, prefix=api_prefix)
