"""Handler for task.created events."""
import logging
from typing import Dict, Any
from sqlmodel import Session
from ..services.audit_logger import AuditLogger

logger = logging.getLogger(__name__)


class TaskCreatedHandler:
    """Handle task.created events."""
    
    @staticmethod
    def handle(event: Dict[str, Any], session: Session) -> None:
        """
        Handle task.created event.
        
        Args:
            event: Event data
            session: Database session
        """
        try:
            data = event.get("data", {})
            metadata = event.get("metadata", {})
            
            AuditLogger.log_action(
                session=session,
                user_id=data.get("user_id"),
                task_id=data.get("id"),
                action="created",
                new_values=data,
                correlation_id=metadata.get("correlationId"),
                causation_id=metadata.get("causationId")
            )
            
            logger.info(f"Logged task.created event for task {data.get('id')}")
            
        except Exception as e:
            logger.error(f"Error handling task.created event: {e}")
            raise
