"""Filter orchestrator for combining multiple filters."""
from typing import List, Optional
from datetime import datetime
from sqlmodel import Session
from ...models.task import Task
from ..filters.priority_filter import PriorityFilter
from ..filters.tag_filter import TagFilter
from ..filters.status_filter import StatusFilter
from ..filters.date_filter import DateFilter
from ..sorting.date_sort import DateSort
from ..sorting.priority_sort import PrioritySort
from ..sorting.creation_sort import CreationSort
from .keyword_search import KeywordSearch


class FilterOrchestrator:
    """Orchestrate multiple filters and sorting options."""
    
    @staticmethod
    def search_and_filter(
        session: Session,
        user_id: str,
        keyword: Optional[str] = None,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
        status: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        sort_by: Optional[str] = None,
        sort_ascending: bool = True
    ) -> List[Task]:
        """
        Search and filter tasks with multiple criteria.
        
        Args:
            session: Database session
            user_id: User ID to filter by
            keyword: Keyword to search for
            priority: Priority level filter
            tags: Tags filter
            status: Status filter
            start_date: Start date filter
            end_date: End date filter
            sort_by: Sort field (due_date, priority, created_at)
            sort_ascending: Sort order
            
        Returns:
            Filtered and sorted list of tasks
        """
        # Start with keyword search if provided
        if keyword:
            tasks = KeywordSearch.search(session, user_id, keyword)
        else:
            # Get all user tasks
            from sqlmodel import select
            query = select(Task).where(Task.user_id == user_id)
            tasks = list(session.exec(query).all())
        
        # Apply filters
        if priority:
            task_ids = {t.id for t in tasks}
            priority_tasks = PriorityFilter.filter(session, user_id, priority)
            tasks = [t for t in priority_tasks if t.id in task_ids]
        
        if tags:
            task_ids = {t.id for t in tasks}
            tag_tasks = TagFilter.filter(session, user_id, tags)
            tasks = [t for t in tag_tasks if t.id in task_ids]
        
        if status:
            task_ids = {t.id for t in tasks}
            status_tasks = StatusFilter.filter(session, user_id, status)
            tasks = [t for t in status_tasks if t.id in task_ids]
        
        if start_date or end_date:
            task_ids = {t.id for t in tasks}
            date_tasks = DateFilter.filter(session, user_id, start_date, end_date)
            tasks = [t for t in date_tasks if t.id in task_ids]
        
        # Apply sorting
        if sort_by == "due_date":
            tasks = DateSort.sort(tasks, sort_ascending)
        elif sort_by == "priority":
            tasks = PrioritySort.sort(tasks, sort_ascending)
        elif sort_by == "created_at":
            tasks = CreationSort.sort(tasks, sort_ascending)
        
        return tasks
