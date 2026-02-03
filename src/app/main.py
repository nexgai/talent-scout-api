"""
# ==============================================================================
# PROJECT: Talent Scout AI
# MODULE:  Main Application Entry Point
# VERSION: 1.0.0 (2026 Release)
# ==============================================================================
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from dotenv import load_dotenv

# Import centralized API router for versioned (v1) endpoints
from app.api.v1.api import api_v1_router

# ==============================================================================
# DYNAMIC ENVIRONMENT SETUP
# ==============================================================================
load_dotenv()

ENV = os.getenv("ENV", "local").lower()
IS_PROD = ENV == "prod"

# Production logs often need JSON format; Local needs readable colors.
logging.basicConfig(
    level=logging.INFO if IS_PROD else logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("TalentScoutAPI")

# ==============================================================================
# LIFESPAN MANAGEMENT
# ==============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Handles startup/shutdown (e.g., DB connection pools, AI Model warming)."""
    logger.info(f"🚀 Initializing Talent Scout AI ({ENV} mode)...")
    try:
        yield 
    finally:
        logger.info("🛑 Shutting down Talent Scout AI Services...")

# ==============================================================================
# SECURITY MIDDLEWARE (Production Grade)
# ==============================================================================
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds essential security headers to every response."""
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        # Enable HSTS only in production
        if IS_PROD:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

# ==============================================================================
# APP INITIALIZATION
# ==============================================================================
app = FastAPI(
    title="Talent Scout AI API",
    description="AI Hiring Platform: JD/CV Parsing, Matching, & Interview Scheduling",
    version="1.0.0",
    lifespan=lifespan,
    # Hide docs in production for security; keep them for local dev
    docs_url="/docs" if not IS_PROD else None,
    redoc_url="/redoc" if not IS_PROD else None,
    openapi_url="/openapi.json" if not IS_PROD else None
)

# ==============================================================================
# MIDDLEWARE STACK
# ==============================================================================

# Trusted Host (Prevent Host Header Injection)
allowed_hosts = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

# Security Headers
app.add_middleware(SecurityHeadersMiddleware)

# CORS (Strict for Prod, Permissive for Local)
origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:5174").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)

# ==============================================================================
# GLOBAL EXCEPTION HANDLING
# ==============================================================================
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all to prevent internal stack traces from leaking to the client."""
    logger.error(f"Critical Error on {request.url.path}: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "message": "Internal Server Error" if IS_PROD else str(exc),
            "hint": "Contact support if the issue persists." if IS_PROD else "Check logs for traceback."
        }
    )

# ==============================================================================
# ROUTER REGISTRATION
# ==============================================================================
app.include_router(api_v1_router, prefix="/api/v1")

# ==============================================================================
# MONITORING ENDPOINTS
# ==============================================================================
@app.get("/", tags=["System"])
async def root():
    return {"service": "Talent Scout AI API", "status": "online"}

@app.get("/health", tags=["System"])
async def health_check():
    """Liveness probe for Docker/K8s."""
    return {
        "status": "healthy",
        "environment": ENV,
        "version": "1.0.0"
    }
