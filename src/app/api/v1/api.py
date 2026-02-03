"""
# ==============================================================================
# PROJECT: Talent Scout AI Platform
# MODULE:  src.app.api.v1.api
# VERSION: 1.0.0 (2026 Release)
#
# DESCRIPTION:
#   Master Router for API Version 1. Aggregates individual resource 
#   routers (Jobs, Users, Interviews, Analysis) into a single namespace.
# ==============================================================================
"""

from fastapi import APIRouter

# Import individual endpoint routers
from app.api.v1.endpoints import (
    jobs,
    user,
    interview,
    cv_analysis
)

# 1. Initialize the Master V1 Router
api_v1_router = APIRouter()

# 2. Aggregation - "Merging" the feature routes
# These prefixes are applied BEFORE the prefixes inside the individual files.
api_v1_router.include_router(
    jobs.router, 
    prefix="/jobs", 
    tags=["Jobs"]
)

api_v1_router.include_router(
    user.router, 
    prefix="/users", 
    tags=["User Management"]
)

api_v1_router.include_router(
    interview.router, 
    prefix="/interviews", 
    tags=["Interviews"]
)

api_v1_router.include_router(
    cv_analysis.router, 
    prefix="/cvs", 
    tags=["CV Analysis"]
)

# Optional: Add version-specific health check or root here
@api_v1_router.get("/status", tags=["System"])
async def get_v1_status():
    """Returns the operational status of the V1 API layer."""
    return {
        "version": "1.0.0",
        "status": "operational",
        "features": ["crewai-integration", "gemini-2.5-flash"]
    }
