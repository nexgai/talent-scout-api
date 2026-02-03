"""
# ==============================================================================
# PROJECT: Talent Scount AI Hiring Platform
# DESCRIPTION: Production Entry Point for FastAPI Application
# AUTHOR: Nexgai Team
# UPDATED: 2026-01-23
# ==============================================================================
"""

# =============================================================================
# LIBRARIES AND CONFIGURATION
# =============================================================================

import logging
import os
import sys

import uvicorn
from dotenv import load_dotenv

# Initialize structured logging for production observability
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("server_entry")

def start_server() -> None:
    """
    Configures and launches the Uvicorn server instance.
    Handles environment variable parsing and production-ready error trapping.
    """
    # Load environment variables from .env file
    load_dotenv()

    try:
        # --- Environment Configurations ---
        # Defaults to 0.0.0.0:8001 for local development
        APP_HOST = os.getenv("APP_HOST", "localhost")
        APP_PORT = int(os.getenv("APP_PORT", 8001))
        
        # --- Development vs Production Mode ---
        # Reload should be 'false' in production environments
        APP_RELOAD = os.getenv("APP_RELOAD", "true").lower() == "true"

        # =========================================================================
        # STARTUP NOTIFICATION
        # =========================================================================
        logger.info(f"""
            -------------------------------------------------------
            🚀 TALENT SCOUT AI: SERVER STARTING
            -------------------------------------------------------
            Host:   {APP_HOST}
            Port:   {APP_PORT}
            Reload: {APP_RELOAD}
            -------------------------------------------------------
            """)

        # --- Uvicorn Run Instance ---
        uvicorn.run(
            "app.main:app",
            host=APP_HOST,
            port=APP_PORT,
            reload=APP_RELOAD,
        )

    except Exception as e:
        logger.critical("Failed to start the application server: %s", str(e))
        sys.exit(1)

if __name__ == "__main__":
    start_server()
