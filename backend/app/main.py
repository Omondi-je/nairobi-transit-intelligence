"""
Nairobi Transit Intelligence Engine — FastAPI main application.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from .models.settings import settings
from .routers import routes

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)
logger = logging.getLogger("nti-backend")

# Application metadata
app = FastAPI(
    title="Nairobi Transit Intelligence Engine",
    description="""
    Production-grade urban transit route optimization system.
    
    Multi-objective pathfinding with uncertainty quantification,
    real-time traffic integration, and structured error recovery.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS — allow frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(routes.router)

@app.get("/")
async def root():
    """API root — system status."""
    return {
        "service": "Nairobi Transit Intelligence Engine",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "docs": "/docs",
            "health": "/routes/health",
            "optimize": "/routes/optimize"
        }
    }


@app.get("/health")
async def health():
    """Global health check."""
    return {
        "status": "healthy",
        "components": {
            "api": "up",
            "geocoding": "up",
            "pathfinding": "up"
        }
    }
