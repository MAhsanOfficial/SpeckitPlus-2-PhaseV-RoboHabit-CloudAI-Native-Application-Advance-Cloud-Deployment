"""
FastAPI application entry point for Recurring Task Service.
Handles recurring task automation.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .services.scheduler import get_recurring_scheduler

# Configure logging
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan manager."""
    logger.info(f"Starting {settings.service_name} v{settings.service_version}")
    
    # Start recurring task scheduler
    scheduler = get_recurring_scheduler()
    await scheduler.start()
    logger.info("Recurring task scheduler started")
    
    yield
    
    # Stop scheduler
    await scheduler.stop()
    logger.info(f"Stopping {settings.service_name}")


# Create FastAPI application
app = FastAPI(
    title="Todo Chatbot - Recurring Task Service",
    description="Recurring task automation service",
    version=settings.service_version,
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.service_name,
        "version": settings.service_version,
        "status": "healthy",
    }


@app.get("/health/live")
async def liveness():
    """Liveness probe."""
    return {"status": "healthy", "service": settings.service_name}


@app.get("/health/ready")
async def readiness():
    """Readiness probe."""
    return {
        "status": "healthy",
        "service": settings.service_name,
        "checks": {"service": "healthy"},
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
