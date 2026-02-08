"""Tag filter for task search."""
from typing import List, Optional
from sqlmodel import select, Session
from ...models.task import Task


class TagFilter:
    """Filter tasks by tags."""
    
    @staticmethod
    def filter(
        session: Session,
        user_id: str,
        tags: Optional[List[str]] = None
    ) -> List[Task]:
        """
        Filter tasks by tags.
        
        Args:
            session: Database session
            user_id: User ID to filter by
            tags: List of tags to filter by
            
        Returns:
            List of tasks matching any of the tags
        """
        query = select(Task).where(Task.user_id == user_id)
        
        if tags:
            # Filter tasks that have any of the specified tags
            filtered_tasks = []
            all_tasks = session.exec(query).all()
            
            for task in all_tasks:
                if task.tags:
                    task_tags = set(task.tags)
                    search_tags = set(tags)
                    if task_tags.intersection(search_tags):
                        filtered_tasks.append(task)
            
            return filtered_tasks
            
        return list(session.exec(query).all())
