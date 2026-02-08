"""
Recurring Task Scheduler for Recurring Task Service
Phase V Cloud-Native Todo Chatbot

This module provides scheduling for recurring tasks using APScheduler.
"""

import logging
from datetime import datetime
from typing import Optional, List

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.jobstores.memory import MemoryJobStore

from ..models.recurring_task import RecurringTask
from ..services.task_creator import get_task_creator
from ..services.execution_calculator import get_execution_calculator
from ..config import settings


logger = logging.getLogger(__name__)


class RecurringTaskScheduler:
    """
    Recurring task scheduler using APScheduler.

    This class manages recurring task execution by periodically checking
    for due tasks and creating instances.
    """

    def __init__(self):
        """Initialize recurring task scheduler."""
        self.scheduler = None
        self.job_store = MemoryJobStore()
        self.is_running = False

    async def start(self) -> None:
        """Start the scheduler."""
        if self.is_running:
            logger.warning("Scheduler already running")
            return

        # Configure scheduler
        jobstores = {"default": self.job_store}
        job_defaults = {
            "coalesce": settings.scheduler_coalesce,
            "max_instances": settings.scheduler_max_instances,
            "misfire_grace_time": settings.scheduler_misfire_grace_time,
        }

        self.scheduler = AsyncIOScheduler(
            jobstores=jobstores,
            job_defaults=job_defaults,
            timezone=settings.scheduler_timezone
        )

        # Schedule periodic check for due recurring tasks
        self.scheduler.add_job(
            func=self._check_due_tasks,
            trigger=IntervalTrigger(
                seconds=settings.recurrence_check_interval_seconds
            ),
            id="check_due_tasks",
            name="Check for due recurring tasks",
            replace_existing=True
        )

        self.scheduler.start()
        self.is_running = True

        logger.info(
            f"Recurring task scheduler started: "
            f"check_interval={settings.recurrence_check_interval_seconds}s, "
            f"timezone={settings.scheduler_timezone}"
        )

    async def stop(self) -> None:
        """Stop the scheduler."""
        if not self.is_running:
            return

        if self.scheduler:
            self.scheduler.shutdown(wait=True)
            self.is_running = False

        logger.info("Recurring task scheduler stopped")

    async def _check_due_tasks(self) -> None:
        """
        Check for due recurring tasks and create instances.

        This method is called periodically by APScheduler.
        """
        try:
            logger.debug("Checking for due recurring tasks")

            # TODO: Query database for due recurring tasks
            # For now, use mock data
            due_tasks = await self._get_due_tasks()

            if not due_tasks:
                logger.debug("No due recurring tasks found")
                return

            logger.info(f"Found {len(due_tasks)} due recurring task(s)")

            # Create task instances
            creator = get_task_creator()
            calculator = get_execution_calculator()

            for recurring_task in due_tasks:
                try:
                    # Create task instance
                    success = await creator.create_instance(recurring_task)

                    if success:
                        # Calculate next execution time
                        import json
                        config = json.loads(recurring_task.recurrence_config)
                        next_time = calculator.calculate_next_execution(
                            pattern=recurring_task.recurrence_pattern,
                            config=config,
                            current_time=recurring_task.next_execution_time
                        )

                        # Update recurring task
                        recurring_task.mark_executed(next_time)

                        # TODO: Save to database
                        logger.info(
                            f"Recurring task executed: id={recurring_task.id}, "
                            f"next_time={next_time}"
                        )
                    else:
                        logger.error(
                            f"Failed to create instance for recurring task: "
                            f"id={recurring_task.id}"
                        )

                except Exception as e:
                    logger.error(
                        f"Error processing recurring task: "
                        f"id={recurring_task.id}, error={str(e)}"
                    )

        except Exception as e:
            logger.error(f"Error checking due tasks: {str(e)}")

    async def _get_due_tasks(self) -> List[RecurringTask]:
        """
        Get recurring tasks that are due for execution.

        Returns:
            List of due recurring tasks
        """
        # TODO: Query database
        # SELECT * FROM recurring_tasks
        # WHERE is_active = true
        # AND next_execution_time <= NOW()
        # ORDER BY next_execution_time
        # LIMIT recurrence_batch_size

        # For now, return empty list
        return []

    async def add_recurring_task(self, recurring_task: RecurringTask) -> bool:
        """
        Add a recurring task to the scheduler.

        Note: This is handled by the periodic check, so no action needed.

        Args:
            recurring_task: Recurring task to add

        Returns:
            bool: True if added successfully
        """
        logger.info(
            f"Recurring task registered: id={recurring_task.id}, "
            f"next_execution={recurring_task.next_execution_time}"
        )
        return True

    async def remove_recurring_task(self, recurring_task_id: str) -> bool:
        """
        Remove a recurring task from the scheduler.

        Note: This is handled by deactivating the task in the database.

        Args:
            recurring_task_id: Recurring task ID to remove

        Returns:
            bool: True if removed successfully
        """
        logger.info(f"Recurring task deactivated: id={recurring_task_id}")
        return True


# Singleton instance
_scheduler: Optional[RecurringTaskScheduler] = None


def get_recurring_scheduler() -> RecurringTaskScheduler:
    """
    Get recurring task scheduler singleton instance.

    Returns:
        RecurringTaskScheduler: Scheduler instance
    """
    global _scheduler

    if _scheduler is None:
        _scheduler = RecurringTaskScheduler()

    return _scheduler
