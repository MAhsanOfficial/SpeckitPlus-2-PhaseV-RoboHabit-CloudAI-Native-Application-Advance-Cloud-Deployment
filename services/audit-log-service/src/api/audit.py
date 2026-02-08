"""Audit log API endpoints."""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from ..services.query_service import QueryService
from ..models.audit_log import AuditLog

router = APIRouter(prefix="/api/audit", tags=["audit"])


def get_session():
    """Get database session."""
    # This will be implemented in main.py
    pass


@router.get("/task/{task_id}", response_model=List[AuditLog])
async def get_task_history(
    task_id: str,
    user_id: str,
    session: Session = Depends(get_session)
):
    """
    Get audit history for a specific task.
    
    Args:
        task_id: Task ID
        user_id: User ID for authorization
        session: Database session
        
    Returns:
        List of audit logs for the task
    """
    try:
        logs = QueryService.get_by_task_id(session, task_id, user_id)
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/user/{user_id}", response_model=List[AuditLog])
async def get_user_history(
    user_id: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 100,
    session: Session = Depends(get_session)
):
    """
    Get audit history for a specific user.
    
    Args:
        user_id: User ID
        start_date: Start date filter
        end_date: End date filter
        limit: Maximum number of logs
        session: Database session
        
    Returns:
        List of audit logs for the user
    """
    try:
        logs = QueryService.get_by_user_id(
            session, user_id, start_date, end_date, limit
        )
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
