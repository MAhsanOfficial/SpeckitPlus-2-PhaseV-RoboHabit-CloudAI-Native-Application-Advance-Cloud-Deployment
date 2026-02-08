"""Keyword search for tasks."""
from typing import List
from sqlmodel import select, Session, or_
from ...models.task import Task


class KeywordSearch:
    """Search tasks by keyword."""
    
    @staticmethod
    def search(
        session: Session,
        user_id: str,
        keyword: str
    ) -> List[Task]:
        """
        Search tasks by keyword in title and description.
        
        Args:
            session: Database session
            user_id: User ID to filter by
            keyword: Keyword to search for
            
        Returns:
            List of tasks matching the keyword
        """
        keyword_lower = keyword.lower()
        
        query = select(Task).where(
            Task.user_id == user_id,
            or_(
                Task.title.ilike(f"%{keyword_lower}%"),
                Task.description.ilike(f"%{keyword_lower}%")
            )
        )
        
        tasks = session.exec(query).all()
        return list(tasks)
