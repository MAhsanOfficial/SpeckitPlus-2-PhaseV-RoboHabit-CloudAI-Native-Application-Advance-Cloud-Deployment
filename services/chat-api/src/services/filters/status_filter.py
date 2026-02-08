"""Status filter for task search."""
from typing import List, Optional
from sqlmodel import select, Session
from ...models.task import Task


class StatusFilter:
    """Filter tasks by status."""
    
    @staticmethod
    def filter(
        session: Session,
        user_id: str,
        status: Optional[str] = None
    ) -> List[Task]:
        """
        Filter tasks by status.
        
        Args:
            session: Database session
            user_id: User ID to filter by
            status: Status (pending, completed, cancelled)
            
        Returns:
            List of tasks matching the status
        """
        query = select(Task).where(Task.user_id == user_id)
        
        if status:
            query = query.where(Task.status == status.lower())
            
        tasks = session.exec(query).all()
        return list(tasks)
