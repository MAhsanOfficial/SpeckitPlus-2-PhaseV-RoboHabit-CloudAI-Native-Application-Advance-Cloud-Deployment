"""
Event publisher base class for Chat API service.
Provides standardized event publishing with idempotency and validation.
"""
import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..config import settings
from ..utils.logging import get_logger
from .dapr_client import dapr_client

logger = get_logger(__name__)


class BaseEvent(BaseModel):
    """Base event schema for all domain events."""
    
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    event_version: str = "1.0"
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    source: str = Field(default_factory=lambda: settings.service_name)
    user_id: str
    data: dict[str, Any]
    metadata: dict[str, str]
    
    class Config:
        json_schema_extra = {
            "example": {
                "event_id": "550e8400-e29b-41d4-a716-446655440000",
                "event_type": "task.created",
                "event_version": "1.0",
                "timestamp": "2026-02-03T12:00:00Z",
                "source": "chat-api",
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "data": {"task_id": "abc123", "title": "Buy groceries"},
                "metadata": {
                    "correlation_id": "550e8400-e29b-41d4-a716-446655440001",
                    "causation_id": "550e8400-e29b-41d4-a716-446655440002"
                }
            }
        }


class EventPublisher:
    """Event publisher with idempotency and validation."""
    
    def __init__(self):
        """Initialize event publisher."""
        self.dapr = dapr_client
    
    async def publish(
        self,
        event: BaseEvent,
        topic: str,
        partition_key: Optional[str] = None,
    ) -> None:
        """
        Publish event to Kafka via Dapr Pub/Sub.
        
        Args:
            event: Event to publish
            topic: Kafka topic name
            partition_key: Optional partition key (defaults to user_id)
        
        Raises:
            Exception: If event publishing fails
        """
        # Use user_id as partition key by default for ordering
        if partition_key is None:
            partition_key = event.user_id
        
        # Convert event to dict
        event_data = event.model_dump()
        
        # Publish event
        await self.dapr.publish_event(
            topic=topic,
            event_data=event_data,
            partition_key=partition_key,
        )
        
        logger.info(
            "event_published",
            event_type=event.event_type,
            event_id=event.event_id,
            topic=topic,
            user_id=event.user_id,
        )
    
    async def publish_with_idempotency(
        self,
        event: BaseEvent,
        topic: str,
        partition_key: Optional[str] = None,
        ttl_seconds: int = 604800,  # 7 days
    ) -> bool:
        """
        Publish event with idempotency check.
        
        Args:
            event: Event to publish
            topic: Kafka topic name
            partition_key: Optional partition key
            ttl_seconds: TTL for idempotency key (default: 7 days)
        
        Returns:
            True if event was published, False if duplicate
        """
        # Check idempotency
        idempotency_key = f"published_events:{settings.service_name}:{event.event_id}"
        existing = await self.dapr.get_state(idempotency_key)
        
        if existing:
            logger.warning(
                "duplicate_event_skipped",
                event_type=event.event_type,
                event_id=event.event_id,
            )
            return False
        
        # Publish event
        await self.publish(event, topic, partition_key)
        
        # Mark as published
        await self.dapr.save_state(
            key=idempotency_key,
            value={
                "published_at": datetime.utcnow().isoformat(),
                "event_type": event.event_type,
                "topic": topic,
            },
            ttl_seconds=ttl_seconds,
        )
        
        return True


# Global event publisher instance
event_publisher = EventPublisher()
