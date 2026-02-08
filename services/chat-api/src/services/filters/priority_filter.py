"""Priority filter for task search."""
from typing import List, Optional
from sqlmodel import select, Session
from ...models.task import Task


class PriorityFilter:
    """Filter tasks by priority level."""
    
    @staticmethod
    def filter(
        session: Session,
        user_id: str,
        priority: Optional[str] = None
    ) -> List[Task]:
        """
        Filter tasks by priority.
        
        Args:
            session: Database session
            user_id: User ID to filter by
            priority: Priority level (low, medium, high)
            
        Returns:
            List of tasks matching the priority
        """
        query = select(Task).where(Task.user_id == user_id)
        
        if priority:
            query = query.where(Task.priority == priority.lower())
            
        tasks = session.exec(query).all()
        return list(tasks)
