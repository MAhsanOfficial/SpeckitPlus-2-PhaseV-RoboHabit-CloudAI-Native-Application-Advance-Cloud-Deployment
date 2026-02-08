"""
Dapr client wrapper for Chat API service.
Provides simplified interface for Dapr Pub/Sub and State Store operations.
"""
import json
from typing import Any, Optional
from uuid import UUID

from dapr.clients import DaprClient
from dapr.clients.grpc._response import DaprResponse

from ..config import settings
from ..utils.logging import get_logger

logger = get_logger(__name__)


class DaprClientWrapper:
    """Wrapper for Dapr client with simplified interface."""
    
    def __init__(self):
        """Initialize Dapr client wrapper."""
        self.dapr_http_port = settings.dapr_http_port
        self.dapr_grpc_port = settings.dapr_grpc_port
        self.pubsub_name = settings.dapr_pubsub_name
        self.state_store_name = settings.dapr_state_store_name
        self._client: Optional[DaprClient] = None
    
    def get_client(self) -> DaprClient:
        """Get or create Dapr client instance."""
        if self._client is None:
            self._client = DaprClient(
                address=f"localhost:{self.dapr_grpc_port}"
            )
        return self._client
    
    async def publish_event(
        self,
        topic: str,
        event_data: dict[str, Any],
        partition_key: Optional[str] = None,
    ) -> None:
        """
        Publish event to Kafka via Dapr Pub/Sub.
        
        Args:
            topic: Kafka topic name
            event_data: Event payload (will be JSON serialized)
            partition_key: Optional partition key for ordering
        
        Raises:
            Exception: If event publishing fails
        """
        try:
            client = self.get_client()
            
            # Prepare metadata
            metadata = {}
            if partition_key:
                metadata["partitionKey"] = partition_key
            
            # Publish event
            client.publish_event(
                pubsub_name=self.pubsub_name,
                topic_name=topic,
                data=json.dumps(event_data),
                data_content_type="application/json",
                metadata=metadata,
            )
            
            logger.info(
                "event_published",
                topic=topic,
                event_type=event_data.get("eventType"),
                event_id=event_data.get("eventId"),
                partition_key=partition_key,
            )
        
        except Exception as e:
            logger.error(
                "event_publish_failed",
                topic=topic,
                event_type=event_data.get("eventType"),
                error=str(e),
            )
            raise
    
    async def get_state(
        self,
        key: str,
    ) -> Optional[dict[str, Any]]:
        """
        Get state from Redis via Dapr State Store.
        
        Args:
            key: State key
        
        Returns:
            State value as dict, or None if not found
        """
        try:
            client = self.get_client()
            
            response: DaprResponse = client.get_state(
                store_name=self.state_store_name,
                key=key,
            )
            
            if response.data:
                return json.loads(response.data)
            return None
        
        except Exception as e:
            logger.error(
                "state_get_failed",
                key=key,
                error=str(e),
            )
            raise
    
    async def save_state(
        self,
        key: str,
        value: dict[str, Any],
        ttl_seconds: Optional[int] = None,
    ) -> None:
        """
        Save state to Redis via Dapr State Store.
        
        Args:
            key: State key
            value: State value (will be JSON serialized)
            ttl_seconds: Optional TTL in seconds
        """
        try:
            client = self.get_client()
            
            # Prepare metadata
            metadata = {}
            if ttl_seconds:
                metadata["ttlInSeconds"] = str(ttl_seconds)
            
            # Save state
            client.save_state(
                store_name=self.state_store_name,
                key=key,
                value=json.dumps(value),
                metadata=metadata,
            )
            
            logger.debug(
                "state_saved",
                key=key,
                ttl_seconds=ttl_seconds,
            )
        
        except Exception as e:
            logger.error(
                "state_save_failed",
                key=key,
                error=str(e),
            )
            raise
    
    async def delete_state(self, key: str) -> None:
        """
        Delete state from Redis via Dapr State Store.
        
        Args:
            key: State key
        """
        try:
            client = self.get_client()
            
            client.delete_state(
                store_name=self.state_store_name,
                key=key,
            )
            
            logger.debug("state_deleted", key=key)
        
        except Exception as e:
            logger.error(
                "state_delete_failed",
                key=key,
                error=str(e),
            )
            raise
    
    def close(self) -> None:
        """Close Dapr client connection."""
        if self._client:
            self._client.close()
            self._client = None


# Global Dapr client instance
dapr_client = DaprClientWrapper()
