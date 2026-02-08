"""Handler for task.updated events."""
import logging
from typing import Dict, Any
from sqlmodel import Session
from ..services.audit_logger import AuditLogger

logger = logging.getLogger(__name__)


class TaskUpdatedHandler:
    """Handle task.updated events."""
    
    @staticmethod
    def handle(event: Dict[str, Any], session: Session) -> None:
        """
        Handle task.updated event.
        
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
                action="updated",
                old_values=data.get("old_values"),
                new_values=data.get("new_values"),
                correlation_id=metadata.get("correlationId"),
                causation_id=metadata.get("causationId")
            )
            
            logger.info(f"Logged task.updated event for task {data.get('id')}")
            
        except Exception as e:
            logger.error(f"Error handling task.updated event: {e}")
            raise
