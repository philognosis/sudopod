"""
Synthetix Foundry - Main Application Entry Point

A scalable, extensible synthetic data generation platform.
"""

import logging
import uvicorn
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.core.config import settings
from app.api.routes import router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("=" * 60)
    logger.info("  SYNTHETIX FOUNDRY - Starting Up")
    logger.info("  Sovereign Data Engineering for Synthetic Data")
    logger.info("=" * 60)

    # Create directories
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.output_dir, exist_ok=True)
    os.makedirs(settings.temp_dir, exist_ok=True)

    logger.info(f"Environment: {settings.environment.value}")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"Demo mode: {settings.demo_mode}")

    # Initialize database (create tables if they don't exist)
    if not settings.demo_mode:
        try:
            from app.core.database import init_db, check_db_connection
            if check_db_connection():
                init_db()
                logger.info("Database initialized successfully")
            else:
                logger.warning("Database not reachable - will retry on first request")
        except Exception as e:
            logger.warning(f"Database initialization deferred: {e}")

        # Check Redis connection
        try:
            from app.core.redis import check_redis_connection
            if check_redis_connection():
                logger.info("Redis connected successfully")
            else:
                logger.warning("Redis not reachable - job queue may not function")
        except Exception as e:
            logger.warning(f"Redis connection check failed: {e}")
    else:
        logger.info("Running in DEMO MODE - no database connections")

    yield

    # Shutdown
    logger.info("Synthetix Foundry shutting down...")


# Create FastAPI application
app = FastAPI(
    title="Synthetix Foundry",
    description="""
    ## Sovereign Data Engineering for Synthetic Data Generation

    Synthetix Foundry is a comprehensive platform for generating realistic synthetic data
    while preserving privacy and data utility.

    ### Key Features:
    - **Multi-Source Connectors**: PostgreSQL, MySQL, SQLite, CSV, JSON, Parquet, and more
    - **Automatic Schema Discovery**: Learns your data structure automatically
    - **PII Detection**: Identifies and protects personally identifiable information
    - **Differential Privacy**: Mathematical privacy guarantees for sensitive data
    - **Hierarchical Data**: Preserves org charts and recursive relationships
    - **Stylometric Protection**: Anonymizes writing styles in text data
    - **Multi-View Generation**: Different privacy levels for Dev, Analytics, ML

    ### The "Train and Seed" Magic:
    Simply connect your data source, click "Train and Seed", and watch as the
    system automatically:
    1. Discovers your schema
    2. Learns data patterns
    3. Identifies relationships
    4. Classifies sensitivity
    5. Trains generation models
    6. Generates rich synthetic data

    **Sudo Won!** 🎉
    """,
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(router, prefix="/api/v1")


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint - returns welcome message"""
    return {
        "name": "Synthetix Foundry",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "api": "/api/v1"
    }


# Serve frontend if available
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        """Serve frontend SPA"""
        file_path = os.path.join(frontend_path, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_path, "index.html"))


def main():
    """Run the application"""
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        workers=1 if settings.debug else settings.workers
    )


if __name__ == "__main__":
    main()
