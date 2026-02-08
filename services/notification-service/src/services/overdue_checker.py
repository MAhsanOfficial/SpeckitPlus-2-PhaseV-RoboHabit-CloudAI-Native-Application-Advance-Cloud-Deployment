"""
Overdue Task Checker for Notification Service
Phase V Cloud-Native Todo Chatbot

This module provides periodic checking for overdue tasks
and sends overdue notifications.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import UUID

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ..services.notification_sender import get_notification_sender
from ..config import settings


logger = logging.getLogger(__name__)


class OverdueChecker:
    """
    Overdue task checker using APScheduler.

    This class periodically checks for overdue tasks and sends
    notifications to users. It runs on a configurable interval
    (default: every hour).
    """

    def __init__(self):
        """Initialize overdue checker."""
        self.scheduler = None
        self.is_running = False

    async def start(self) -> None:
        """Start the overdue checker."""
        if self.is_running:
            logger.warning("Overdue checker already running")
            return

        # Configure scheduler
        self.scheduler = AsyncIOScheduler(
            timezone=settings.scheduler_timezone
        )

        # Schedule overdue check job
        self.scheduler.add_job(
            func=self._check_overdue_tasks,
            trigger=IntervalTrigger(
                minutes=settings.overdue_check_interval_minutes
            ),
            id="overdue_checker",
            name="Check for overdue tasks",
            replace_existing=True
        )

        self.scheduler.start()
        self.is_running = True

        logger.info(
            f"Overdue checker started: "
            f"interval={settings.overdue_check_interval_minutes} minutes"
        )

    async def stop(self) -> None:
        """Stop the overdue checker."""
        if not self.is_running:
            return

        if self.scheduler:
            self.scheduler.shutdown(wait=True)
            self.is_running = False

        logger.info("Overdue checker stopped")

    async def _check_overdue_tasks(self) -> None:
        """
        Check for overdue tasks and send notifications.

        This method is called periodically by APScheduler.
        It queries for tasks that are overdue and sends notifications.
        """
        try:
            logger.info("Checking for overdue tasks")

            # TODO: Query database for overdue tasks
            # For now, this is a placeholder implementation
            # In production, would query task database via Dapr State Store
            # or via API call to task service

            overdue_tasks = await self._get_overdue_tasks()

            if not overdue_tasks:
                logger.debug("No overdue tasks found")
                return

            logger.info(f"Found {len(overdue_tasks)} overdue task(s)")

            # Send notifications for overdue tasks
            sender = get_notification_sender()

            for task in overdue_tasks:
                try:
                    await self._send_overdue_notification(task, sender)
                except Exception as e:
                    logger.error(
                        f"Error sending overdue notification for task "
                        f"{task.get('task_id')}: {str(e)}"
                    )

            logger.info(
                f"Sent overdue notifications for {len(overdue_tasks)} task(s)"
            )

        except Exception as e:
            logger.error(f"Error checking overdue tasks: {str(e)}")

    async def _get_overdue_tasks(self) -> List[Dict[str, Any]]:
        """
        Get list of overdue tasks.

        This method queries for tasks that are past their due date
        and have not been completed.

        Returns:
            List of overdue task dictionaries
        """
        try:
            # TODO: Implement actual database query
            # For now, return empty list
            # In production, would:
            # 1. Query Dapr State Store for tasks
            # 2. Filter for tasks with due_date < now and status != completed
            # 3. Check if overdue notification already sent today

            # Placeholder implementation
            overdue_tasks = []

            return overdue_tasks

        except Exception as e:
            logger.error(f"Error getting overdue tasks: {str(e)}")
            return []

    async def _send_overdue_notification(
        self,
        task: Dict[str, Any],
        sender
    ) -> None:
        """
        Send overdue notification for a task.

        Args:
            task: Task dictionary
            sender: NotificationSender instance
        """
        try:
            task_id = task.get("task_id")
            user_id = task.get("user_id")
            title = task.get("title", "Task")
            due_date = task.get("due_date")

            # Calculate how overdue
            if due_date:
                try:
                    due_date_dt = datetime.fromisoformat(
                        due_date.replace("Z", "+00:00")
                    )
                    overdue_hours = int(
                        (datetime.utcnow() - due_date_dt).total_seconds() / 3600
                    )
                    overdue_text = f"{overdue_hours} hour(s)" if overdue_hours < 24 else f"{overdue_hours // 24} day(s)"
                except Exception:
                    overdue_text = "some time"
            else:
                overdue_text = "some time"

            message = f"Task '{title}' is overdue by {overdue_text}"

            # Send notification
            success = await sender.send_notification(
                user_id=user_id,
                task_id=task_id,
                reminder_id=f"overdue_{task_id}",
                channel=settings.webhook_enabled and "webhook" or "push",
                message=message,
                metadata={
                    "task_title": title,
                    "task_due_date": due_date,
                    "overdue_text": overdue_text
                }
            )

            if success:
                logger.info(
                    f"Overdue notification sent: task_id={task_id}, "
                    f"user_id={user_id}"
                )
            else:
                logger.error(
                    f"Failed to send overdue notification: task_id={task_id}"
                )

        except Exception as e:
            logger.error(
                f"Error sending overdue notification: {str(e)}"
            )


# Singleton instance
_checker: Optional[OverdueChecker] = None


def get_overdue_checker() -> OverdueChecker:
    """
    Get overdue checker singleton instance.

    Returns:
        OverdueChecker: Checker instance
    """
    global _checker

    if _checker is None:
        _checker = OverdueChecker()

    return _checker
