"""Audit log query service."""
from typing import List, Optional
from datetime import datetime
from sqlmodel import Session, select
from ..models.audit_log import AuditLog


class QueryService:
    """Service for querying audit logs."""
    
    @staticmethod
    def get_by_task_id(
        session: Session,
        task_id: str,
        user_id: str
    ) -> List[AuditLog]:
        """
        Get audit logs for a specific task.
        
        Args:
            session: Database session
            task_id: Task ID
            user_id: User ID for authorization
            
        Returns:
            List of audit logs for the task
        """
        query = select(AuditLog).where(
            AuditLog.task_id == task_id,
            AuditLog.user_id == user_id
        ).order_by(AuditLog.timestamp.desc())
        
        logs = session.exec(query).all()
        return list(logs)
    
    @staticmethod
    def get_by_user_id(
        session: Session,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[AuditLog]:
        """
        Get audit logs for a specific user.
        
        Args:
            session: Database session
            user_id: User ID
            start_date: Start date filter
            end_date: End date filter
            limit: Maximum number of logs to return
            
        Returns:
            List of audit logs for the user
        """
        query = select(AuditLog).where(AuditLog.user_id == user_id)
        
        if start_date:
            query = query.where(AuditLog.timestamp >= start_date)
        
        if end_date:
            query = query.where(AuditLog.timestamp <= end_date)
        
        query = query.order_by(AuditLog.timestamp.desc()).limit(limit)
        
        logs = session.exec(query).all()
        return list(logs)
