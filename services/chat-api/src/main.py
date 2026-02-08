"""
FastAPI application entry point for Chat API service.
Provides natural language chat interface for task management.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import health
from .config import settings
from .utils.logging import configure_logging, get_logger

# Configure logging
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info(
        "service_starting",
        service=settings.service_name,
        version=settings.service_version,
        environment=settings.environment,
    )
    
    # TODO: Initialize database connection pool
    # TODO: Initialize Dapr client
    # TODO: Download spaCy model if needed
    
    yield
    
    # Shutdown
    logger.info("service_stopping", service=settings.service_name)
    
    # TODO: Close database connections
    # TODO: Close Dapr client


# Create FastAPI application
app = FastAPI(
    title="Todo Chatbot - Chat API",
    description="Natural language chat interface for task management",
    version=settings.service_version,
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)

# Import and include chat router
from .api import chat
app.include_router(chat.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.service_name,
        "version": settings.service_version,
        "status": "healthy",
        "docs": "/docs" if settings.debug else "disabled",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
