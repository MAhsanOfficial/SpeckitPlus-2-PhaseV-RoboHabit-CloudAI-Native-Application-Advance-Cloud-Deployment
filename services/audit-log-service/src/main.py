"""
FastAPI application entry point for Audit Log Service.
Handles immutable audit trail for task operations.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .api.audit import router as audit_router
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
    logger.info("Audit log service ready to receive events")
    yield
    logger.info(f"Stopping {settings.service_name}")


# Create FastAPI application
app = FastAPI(
    title="Todo Chatbot - Audit Log Service",
    description="Immutable audit trail service",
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


# Include audit API router
app.include_router(audit_router)


# Dapr Pub/Sub event subscriptions
@app.get("/dapr/subscribe")
async def subscribe():
    """Dapr subscription endpoint."""
    return [
        {
            "pubsubname": "pubsub",
            "topic": "task.created",
            "route": "/events/task-created",
        },
        {
            "pubsubname": "pubsub",
            "topic": "task.updated",
            "route": "/events/task-updated",
        },
        {
            "pubsubname": "pubsub",
            "topic": "task.completed",
            "route": "/events/task-completed",
        },
        {
            "pubsubname": "pubsub",
            "topic": "task.deleted",
            "route": "/events/task-deleted",
        },
    ]


@app.post("/events/task-created")
async def on_task_created(event: dict):
    """Handle task.created event."""
    await handle_task_created(event)
    return {"status": "ok"}


@app.post("/events/task-updated")
async def on_task_updated(event: dict):
    """Handle task.updated event."""
    await handle_task_updated(event)
    return {"status": "ok"}


@app.post("/events/task-completed")
async def on_task_completed(event: dict):
    """Handle task.completed event."""
    await handle_task_completed(event)
    return {"status": "ok"}


@app.post("/events/task-deleted")
async def on_task_deleted(event: dict):
    """Handle task.deleted event."""
    await handle_task_deleted(event)
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
