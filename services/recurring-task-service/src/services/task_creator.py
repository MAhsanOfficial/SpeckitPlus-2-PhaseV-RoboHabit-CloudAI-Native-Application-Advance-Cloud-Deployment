"""
Task Instance Creator for Recurring Task Service
Phase V Cloud-Native Todo Chatbot

This module creates task instances from recurring task templates.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from ..models.recurring_task import RecurringTask
from ..services.events.instance_created import publish_instance_created
from ..config import settings


logger = logging.getLogger(__name__)


class TaskCreator:
    """
    Task instance creator.

    This class creates task instances from recurring task templates
    and publishes events to Kafka for the Task Service to consume.
    """

    def __init__(self):
        """Initialize task creator."""
        pass

    async def create_instance(
        self,
        recurring_task: RecurringTask,
        due_date: Optional[datetime] = None
    ) -> bool:
        """
        Create a task instance from recurring task template.

        Args:
            recurring_task: Recurring task template
            due_date: Optional due date for the task instance

        Returns:
            bool: True if created successfully
        """
        try:
            # Generate task ID
            task_id = str(uuid4())

            # Calculate due date if not provided
            if due_date is None:
                # Default: due at next execution time
                due_date = recurring_task.next_execution_time

            # Build task title (could include date/instance number)
            task_title = recurring_task.title

            logger.info(
                f"Creating task instance: recurring_task_id={recurring_task.id}, "
                f"task_id={task_id}, title={task_title}, due_date={due_date}"
            )

            # Publish recurring.instance.created event
            success = await publish_instance_created(
                task_id=task_id,
                recurring_task_id=str(recurring_task.id),
                user_id=str(recurring_task.user_id),
                title=task_title,
                description=recurring_task.description,
                priority=recurring_task.priority,
                tags=recurring_task.tags.split(",") if recurring_task.tags else [],
                due_date=due_date.isoformat() + "Z",
                next_execution_time=recurring_task.next_execution_time.isoformat() + "Z"
            )

            if success:
                logger.info(
                    f"Task instance created: task_id={task_id}, "
                    f"recurring_task_id={recurring_task.id}"
                )
                return True
            else:
                logger.error(
                    f"Failed to publish instance.created event: "
                    f"recurring_task_id={recurring_task.id}"
                )
                return False

        except Exception as e:
            logger.error(
                f"Error creating task instance: "
                f"recurring_task_id={recurring_task.id}, error={str(e)}"
            )
            return False

    async def create_instances_batch(
        self,
        recurring_tasks: list[RecurringTask]
    ) -> int:
        """
        Create task instances for multiple recurring tasks.

        Args:
            recurring_tasks: List of recurring tasks

        Returns:
            int: Number of instances created
        """
        created_count = 0

        for recurring_task in recurring_tasks:
            success = await self.create_instance(recurring_task)
            if success:
                created_count += 1

        logger.info(
            f"Created {created_count}/{len(recurring_tasks)} task instances"
        )

        return created_count


# Singleton instance
_creator: Optional[TaskCreator] = None


def get_task_creator() -> TaskCreator:
    """
    Get task creator singleton instance.

    Returns:
        TaskCreator: Creator instance
    """
    global _creator

    if _creator is None:
        _creator = TaskCreator()

    return _creator
