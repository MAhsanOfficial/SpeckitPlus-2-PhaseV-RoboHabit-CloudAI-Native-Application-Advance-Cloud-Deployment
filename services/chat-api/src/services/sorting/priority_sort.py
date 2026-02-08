"""Priority sorting for tasks."""
from typing import List
from ...models.task import Task


class PrioritySort:
    """Sort tasks by priority."""
    
    PRIORITY_ORDER = {
        "high": 3,
        "medium": 2,
        "low": 1
    }
    
    @staticmethod
    def sort(tasks: List[Task], ascending: bool = False) -> List[Task]:
        """
        Sort tasks by priority.
        
        Args:
            tasks: List of tasks to sort
            ascending: Sort in ascending order (low to high)
            
        Returns:
            Sorted list of tasks
        """
        return sorted(
            tasks,
            key=lambda t: PrioritySort.PRIORITY_ORDER.get(t.priority, 0),
            reverse=not ascending
        )
