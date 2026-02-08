"""
Idempotency handler for event processing.
Ensures exactly-once processing of events using Dapr State Store.
"""
from datetime import datetime
from typing import Any, Callable, Optional

from ..config import settings
from ..utils.logging import get_logger
from .dapr_client import dapr_client

logger = get_logger(__name__)


class IdempotencyHandler:
    """Handler for idempotent event processing."""
    
    def __init__(self):
        """Initialize idempotency handler."""
        self.dapr = dapr_client
        self.service_name = settings.service_name
    
    async def is_processed(self, event_id: str) -> bool:
        """
        Check if event has already been processed.
        
        Args:
            event_id: Event ID to check
        
        Returns:
            True if event was already processed, False otherwise
        """
        key = f"processed_events:{self.service_name}:{event_id}"
        state = await self.dapr.get_state(key)
        return state is not None
    
    async def mark_processed(
        self,
        event_id: str,
        event_type: str,
        result: Optional[dict[str, Any]] = None,
        ttl_seconds: int = 604800,  # 7 days
    ) -> None:
        """
        Mark event as processed.
        
        Args:
            event_id: Event ID
            event_type: Event type
            result: Optional processing result
            ttl_seconds: TTL for idempotency key (default: 7 days)
        """
        key = f"processed_events:{self.service_name}:{event_id}"
        value = {
            "processed_at": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "result": result or {"status": "success"},
        }
        
        await self.dapr.save_state(
            key=key,
            value=value,
            ttl_seconds=ttl_seconds,
        )
        
        logger.debug(
            "event_marked_processed",
            event_id=event_id,
            event_type=event_type,
        )
    
    async def process_with_idempotency(
        self,
        event_id: str,
        event_type: str,
        handler: Callable,
        *args,
        **kwargs,
    ) -> dict[str, Any]:
        """
        Process event with idempotency guarantee.
        
        Args:
            event_id: Event ID
            event_type: Event type
            handler: Event handler function
            *args: Positional arguments for handler
            **kwargs: Keyword arguments for handler
        
        Returns:
            Processing result
        """
        # Check if already processed
        if await self.is_processed(event_id):
            logger.info(
                "duplicate_event_skipped",
                event_id=event_id,
                event_type=event_type,
            )
            return {"status": "duplicate", "message": "Event already processed"}
        
        # Process event
        try:
            result = await handler(*args, **kwargs)
            
            # Mark as processed
            await self.mark_processed(event_id, event_type, result)
            
            logger.info(
                "event_processed",
                event_id=event_id,
                event_type=event_type,
            )
            
            return result
        
        except Exception as e:
            logger.error(
                "event_processing_failed",
                event_id=event_id,
                event_type=event_type,
                error=str(e),
            )
            raise


# Global idempotency handler instance
idempotency_handler = IdempotencyHandler()
