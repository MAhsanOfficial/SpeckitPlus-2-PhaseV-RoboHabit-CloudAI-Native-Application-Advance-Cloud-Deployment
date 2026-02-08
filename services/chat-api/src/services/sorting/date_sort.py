"""Date sorting for tasks."""
from typing import List
from ...models.task import Task


class DateSort:
    """Sort tasks by due date."""
    
    @staticmethod
    def sort(tasks: List[Task], ascending: bool = True) -> List[Task]:
        """
        Sort tasks by due date.
        
        Args:
            tasks: List of tasks to sort
            ascending: Sort in ascending order (earliest first)
            
        Returns:
            Sorted list of tasks
        """
        # Tasks without due dates go to the end
        tasks_with_dates = [t for t in tasks if t.due_date is not None]
        tasks_without_dates = [t for t in tasks if t.due_date is None]
        
        sorted_tasks = sorted(
            tasks_with_dates,
            key=lambda t: t.due_date,
            reverse=not ascending
        )
        
        return sorted_tasks + tasks_without_dates
