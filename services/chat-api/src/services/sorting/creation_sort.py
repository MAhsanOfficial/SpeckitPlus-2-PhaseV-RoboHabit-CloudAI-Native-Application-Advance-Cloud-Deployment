"""Creation date sorting for tasks."""
from typing import List
from ...models.task import Task


class CreationSort:
    """Sort tasks by creation date."""
    
    @staticmethod
    def sort(tasks: List[Task], ascending: bool = False) -> List[Task]:
        """
        Sort tasks by creation date.
        
        Args:
            tasks: List of tasks to sort
            ascending: Sort in ascending order (oldest first)
            
        Returns:
            Sorted list of tasks
        """
        return sorted(
            tasks,
            key=lambda t: t.created_at,
            reverse=not ascending
        )
