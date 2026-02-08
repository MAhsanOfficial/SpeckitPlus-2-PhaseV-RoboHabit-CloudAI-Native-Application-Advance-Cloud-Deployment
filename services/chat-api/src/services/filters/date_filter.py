"""Date filter for task search."""
from typing import List, Optional
from datetime import datetime
from sqlmodel import select, Session
from ...models.task import Task


class DateFilter:
    """Filter tasks by due date range."""
    
    @staticmethod
    def filter(
        session: Session,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Task]:
        """
        Filter tasks by due date range.
        
        Args:
            session: Database session
            user_id: User ID to filter by
            start_date: Start of date range
            end_date: End of date range
            
        Returns:
            List of tasks within the date range
        """
        query = select(Task).where(Task.user_id == user_id)
        
        if start_date:
            query = query.where(Task.due_date >= start_date)
            
        if end_date:
            query = query.where(Task.due_date <= end_date)
            
        tasks = session.exec(query).all()
        return list(tasks)
