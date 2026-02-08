"""
FastAPI application entry point for Notification Service.
Handles reminders and notifications for tasks.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict, Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from cloudevents.http import from_http

from .config import settings
from .services.scheduler import get_scheduler
from .services.overdue_checker import get_overdue_checker
from .handlers.task_created_handler import handle_task_created
from .handlers.task_updated_handler import handle_task_updated
from .handlers.task_completed_handler import handle_task_completed
from .handlers.task_deleted_handler import handle_task_deleted

# Configure logging
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan manager."""
    logger.info(f"Starting {settings.service_name} v{settings.service_version}")
    
    # Start reminder scheduler
    scheduler = get_scheduler()
    await scheduler.start()
    logger.info("Reminder scheduler started")
    
    # Start overdue checker
    checker = get_overdue_checker()
    await checker.start()
    logger.info("Overdue checker started")
    
    yield
    
    # Stop scheduler and checker
    await scheduler.stop()
    await checker.stop()
    logger.info(f"Stopping {settings.service_name}")


# Create FastAPI application
app = FastAPI(
    title="Todo Chatbot - Notification Service",
    description="Reminder and notification service",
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
