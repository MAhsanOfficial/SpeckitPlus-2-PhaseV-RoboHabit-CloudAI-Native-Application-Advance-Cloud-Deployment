"""
Reminder Scheduler for Notification Service
Phase V Cloud-Native Todo Chatbot

This module provides reminder scheduling using APScheduler.
It manages scheduled reminders and triggers notifications at the appropriate time.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from apscheduler.jobstores.memory import MemoryJobStore

from ..models.reminder import Reminder
from ..services.notification_sender import get_notification_sender
from ..services.events.reminder_sent import publish_reminder_sent
from ..config import settings


logger = logging.getLogger(__name__)


class ReminderScheduler:
    """
    Reminder scheduler using APScheduler.

    This class manages scheduled reminders and triggers notifications
    at the appropriate time. It uses APScheduler for job scheduling
    and supports reminder cancellation and rescheduling.
    """

    def __init__(self):
        """Initialize reminder scheduler."""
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

        self.scheduler.start()
        self.is_running = True

        logger.info(
            f"Reminder scheduler started: "
            f"timezone={settings.scheduler_timezone}, "
            f"max_instances={settings.scheduler_max_instances}"
        )

    async def stop(self) -> None:
        """Stop the scheduler."""
        if not self.is_running:
            return

        if self.scheduler:
            self.scheduler.shutdown(wait=True)
            self.is_running = False

        logger.info("Reminder scheduler stopped")

    async def schedule_reminder(self, reminder: Reminder) -> bool:
        """
        Schedule a reminder.

        Args:
            reminder: Reminder to schedule

        Returns:
            bool: True if scheduled successfully
        """
        try:
            if not self.is_running:
                logger.error("Scheduler not running, cannot schedule reminder")
                return False

            # Create job ID
            job_id = f"reminder_{reminder.id}"

            # Check if job already exists
            existing_job = self.scheduler.get_job(job_id)
            if existing_job:
                logger.warning(
                    f"Job {job_id} already exists, removing and rescheduling"
                )
                self.scheduler.remove_job(job_id)

            # Schedule job
            self.scheduler.add_job(
                func=self._send_reminder,
                trigger=DateTrigger(run_date=reminder.reminder_time),
                args=[reminder],
                id=job_id,
                name=f"Reminder for task {reminder.task_id}",
                replace_existing=True
            )

            logger.info(
                f"Reminder scheduled: reminder_id={reminder.id}, "
                f"task_id={reminder.task_id}, "
                f"reminder_time={reminder.reminder_time}"
            )

            return True

        except Exception as e:
            logger.error(f"Error scheduling reminder: {str(e)}")
            return False

    async def cancel_reminder(self, reminder_id: UUID) -> bool:
        """
        Cancel a scheduled reminder.

        Args:
            reminder_id: Reminder ID to cancel

        Returns:
            bool: True if cancelled successfully
        """
        try:
            job_id = f"reminder_{reminder_id}"

            # Check if job exists
            job = self.scheduler.get_job(job_id)
            if not job:
                logger.debug(f"Job {job_id} not found, already executed or cancelled")
                return True

            # Remove job
            self.scheduler.remove_job(job_id)

            logger.info(f"Reminder cancelled: reminder_id={reminder_id}")

            return True

        except Exception as e:
            logger.error(f"Error cancelling reminder: {str(e)}")
            return False

    async def cancel_reminders_for_task(self, task_id: str) -> int:
        """
        Cancel all reminders for a task.

        Args:
            task_id: Task ID

        Returns:
            int: Number of reminders cancelled
        """
        try:
            # Get all jobs
            jobs = self.scheduler.get_jobs()

            cancelled_count = 0
            for job in jobs:
                # Check if job is for this task
                if job.args and len(job.args) > 0:
                    reminder = job.args[0]
                    if isinstance(reminder, Reminder) and str(reminder.task_id) == task_id:
                        self.scheduler.remove_job(job.id)
                        cancelled_count += 1

            logger.info(
                f"Cancelled {cancelled_count} reminder(s) for task {task_id}"
            )

            return cancelled_count

        except Exception as e:
            logger.error(f"Error cancelling reminders for task: {str(e)}")
            return 0

    async def get_scheduled_reminders(self) -> List[dict]:
        """
        Get all scheduled reminders.

        Returns:
            List of scheduled reminder info
        """
        try:
            jobs = self.scheduler.get_jobs()

            reminders = []
            for job in jobs:
                if job.args and len(job.args) > 0:
                    reminder = job.args[0]
                    if isinstance(reminder, Reminder):
                        reminders.append({
                            "reminder_id": str(reminder.id),
                            "task_id": str(reminder.task_id),
                            "user_id": str(reminder.user_id),
                            "reminder_time": reminder.reminder_time.isoformat(),
                            "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None
                        })

            return reminders

        except Exception as e:
            logger.error(f"Error getting scheduled reminders: {str(e)}")
            return []

    async def _send_reminder(self, reminder: Reminder) -> None:
        """
        Send a reminder notification.

        This method is called by APScheduler when a reminder is due.

        Args:
            reminder: Reminder to send
        """
        try:
            logger.info(
                f"Sending reminder: reminder_id={reminder.id}, "
                f"task_id={reminder.task_id}, user_id={reminder.user_id}"
            )

            # Get notification sender
            sender = get_notification_sender()

            # Send notification
            success = await sender.send_notification(
                user_id=str(reminder.user_id),
                task_id=str(reminder.task_id),
                reminder_id=str(reminder.id),
                channel=reminder.notification_channel,
                message=reminder.notification_message or "Task reminder"
            )

            if success:
                # Mark reminder as sent
                reminder.mark_sent()

                # Publish reminder.sent event
                await publish_reminder_sent(
                    reminder_id=str(reminder.id),
                    task_id=str(reminder.task_id),
                    user_id=str(reminder.user_id),
                    sent_at=reminder.sent_at.isoformat() + "Z",
                    channel=reminder.notification_channel
                )

                logger.info(
                    f"Reminder sent successfully: reminder_id={reminder.id}"
                )
            else:
                logger.error(
                    f"Failed to send reminder: reminder_id={reminder.id}"
                )

        except Exception as e:
            logger.error(
                f"Error sending reminder: reminder_id={reminder.id}, "
                f"error={str(e)}"
            )


# Singleton instance
_scheduler: Optional[ReminderScheduler] = None


def get_scheduler() -> ReminderScheduler:
    """
    Get reminder scheduler singleton instance.

    Returns:
        ReminderScheduler: Scheduler instance
    """
    global _scheduler

    if _scheduler is None:
        _scheduler = ReminderScheduler()

    return _scheduler
