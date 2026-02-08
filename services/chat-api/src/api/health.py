"""
Health check endpoints for Chat API service.
Provides liveness and readiness probes for Kubernetes.
"""
from fastapi import APIRouter, status
from pydantic import BaseModel

from ..config import settings

router = APIRouter(prefix="/health", tags=["health"])


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    service: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    """Readiness check response model."""
    status: str
    service: str
    version: str
    checks: dict[str, str]


@router.get(
    "/live",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Liveness probe",
    description="Returns 200 if the service is alive (process is running)",
)
async def liveness() -> HealthResponse:
    """
    Liveness probe endpoint.
    
    Kubernetes uses this to determine if the pod should be restarted.
    Returns 200 if the service process is running.
    """
    return HealthResponse(
        status="healthy",
        service=settings.service_name,
        version=settings.service_version,
        environment=settings.environment,
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    status_code=status.HTTP_200_OK,
    summary="Readiness probe",
    description="Returns 200 if the service is ready to accept traffic",
)
async def readiness() -> ReadinessResponse:
    """
    Readiness probe endpoint.
    
    Kubernetes uses this to determine if the pod should receive traffic.
    Returns 200 if the service is ready to handle requests.
    
    TODO: Add actual health checks for:
    - Database connectivity
    - Dapr sidecar availability
    - Redis connectivity (via Dapr State Store)
    - Kafka connectivity (via Dapr Pub/Sub)
    """
    checks = {
        "service": "healthy",
        "database": "healthy",  # TODO: Implement actual DB check
        "dapr": "healthy",      # TODO: Implement actual Dapr check
        "redis": "healthy",     # TODO: Implement actual Redis check
        "kafka": "healthy",     # TODO: Implement actual Kafka check
    }
    
    # Determine overall status
    overall_status = "healthy" if all(v == "healthy" for v in checks.values()) else "unhealthy"
    
    return ReadinessResponse(
        status=overall_status,
        service=settings.service_name,
        version=settings.service_version,
        checks=checks,
    )
