"""Audit logger service."""
from typing import Optional, Dict, Any
from datetime import datetime
from sqlmodel import Session
from ..models.audit_log import AuditLog


class AuditLogger:
    """Service for logging audit events."""
    
    @staticmethod
    def log_action(
        session: Session,
        user_id: str,
        task_id: str,
        action: str,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        causation_id: Optional[str] = None
    ) -> AuditLog:
        """
        Log an audit event.
        
        Args:
            session: Database session
            user_id: User ID
            task_id: Task ID
            action: Action performed
            old_values: Old values before change
            new_values: New values after change
            correlation_id: Correlation ID for tracing
            causation_id: Causation ID for tracing
            
        Returns:
            Created audit log entry
        """
        audit_log = AuditLog(
            user_id=user_id,
            task_id=task_id,
            action=action,
            old_values=old_values,
            new_values=new_values,
            correlation_id=correlation_id,
            causation_id=causation_id,
            timestamp=datetime.utcnow()
        )
        
        session.add(audit_log)
        session.commit()
        session.refresh(audit_log)
        
        return audit_log
