import os
import warnings
from contextlib import asynccontextmanager

# Suppress harmless urllib3/chardet mismatch warnings from requests
warnings.filterwarnings("ignore", message="urllib3.*or chardet.*doesn't match a supported version")

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.database import init_db
from app.core.security import get_or_create_server_ed25519_keypair
from app.storage.service import storage_service

# Import API Routers
from app.api.v1.auth import router as auth_router
from app.api.v1.assets import router as assets_router
from app.api.v1.media import router as media_router
from app.api.v1.protection import router as protection_router
from app.api.v1.matches import router as matches_router
from app.api.v1.monitoring import router as monitoring_router
from app.api.v1.blockchain import router as blockchain_router
from app.api.v1.verify import router as verify_router
from app.api.v1.dashboard import router as dashboard_router


# Initialize DB and Ed25519 on load
init_db()
get_or_create_server_ed25519_keypair()

app = FastAPI(
    title=f"{settings.APP_NAME} API",
    description="AI Media Forensics, Digital Authorship, Content Protection & Blockchain-Based Provenance Platform",
    version="1.0.0"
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
        "storage_backend": settings.STORAGE_BACKEND,
        "blockchain_enabled": settings.BLOCKCHAIN_ENABLED
    }


# Include versioned API routers under /api/v1
api_prefix = "/api/v1"
app.include_router(auth_router, prefix=api_prefix)
app.include_router(assets_router, prefix=api_prefix)
app.include_router(media_router, prefix=api_prefix)
app.include_router(protection_router, prefix=api_prefix)
app.include_router(matches_router, prefix=api_prefix)
app.include_router(monitoring_router, prefix=api_prefix)
app.include_router(blockchain_router, prefix=api_prefix)
app.include_router(verify_router, prefix=api_prefix)
app.include_router(dashboard_router, prefix=api_prefix)
