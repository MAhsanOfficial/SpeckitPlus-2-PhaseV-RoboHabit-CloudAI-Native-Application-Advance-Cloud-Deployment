"""
Task Created Event Handler for Notification Service
Phase V Cloud-Native Todo Chatbot

This module handles task.created events and schedules reminders for tasks with due dates.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any
from uuid import uuid4

from ..models.reminder import Reminder
from ..services.scheduler import get_scheduler
from ..services.events.reminder_scheduled import publish_reminder_scheduled
from ..config import settings


logger = logging.getLogger(__name__)


async def handle_task_created(event: Dict[str, Any]) -> Dict[str, str]:
    """
    Handle task.created event.

    When a task is created with a due date, schedule a reminder
    to be sent before the due date (default: 1 hour before).

    Args:
        event: Task created event

    Returns:
        dict: Processing result
    """
    try:
        # Extract event data
        event_id = event.get("eventId")
        user_id = event.get("userId")
        data = event.get("data", {})

        task_id = data.get("taskId")
        title = data.get("title")
        due_date_str = data.get("dueDate")

        logger.info(
            f"Processing task.created event: "
            f"event_id={event_id}, task_id={task_id}, "
            f"user_id={user_id}, due_date={due_date_str}"
        )

        # Check if task has due date
        if not due_date_str:
            logger.debug(f"Task {task_id} has no due date, skipping reminder")
            return {"status": "skipped", "message": "No due date"}

        # Parse due date
        try:
            due_date = datetime.fromisoformat(due_date_str.replace("Z", "+00:00"))
        except (ValueError, AttributeError) as e:
            logger.error(f"Invalid due date format: {due_date_str}, error={str(e)}")
            return {"status": "error", "message": "Invalid due date format"}

        # Calculate reminder time (default: 1 hour before due date)
        reminder_advance_minutes = settings.reminder_default_advance_minutes
        reminder_time = due_date - timedelta(minutes=reminder_advance_minutes)

        # Check if reminder time is in the past
        if reminder_time < datetime.utcnow():
            logger.warning(
                f"Reminder time is in the past: {reminder_time}, "
                f"using current time + 5 minutes"
            )
            reminder_time = datetime.utcnow() + timedelta(minutes=5)

        # Create reminder
        reminder = Reminder(
            id=uuid4(),
            task_id=task_id,
            user_id=user_id,
            reminder_time=reminder_time,
            reminder_type="due_date",
            status="scheduled",
            notification_channel=settings.webhook_enabled and "webhook" or "push",
            notification_message=f"Reminder: {title} is due soon"
        )

        # Schedule reminder
        scheduler = get_scheduler()
        success = await scheduler.schedule_reminder(reminder)

        if success:
            # Publish reminder.scheduled event
            await publish_reminder_scheduled(
                reminder_id=str(reminder.id),
                task_id=task_id,
                user_id=user_id,
                reminder_time=reminder_time.isoformat() + "Z",
                reminder_type="due_date"
            )

            logger.info(
                f"Reminder scheduled: reminder_id={reminder.id}, "
                f"task_id={task_id}, reminder_time={reminder_time}"
            )

            return {
                "status": "success",
                "message": "Reminder scheduled",
                "reminder_id": str(reminder.id)
            }
        else:
            logger.error(f"Failed to schedule reminder for task {task_id}")
            return {"status": "error", "message": "Failed to schedule reminder"}

    except Exception as e:
        logger.error(f"Error handling task.created event: {str(e)}")
        return {"status": "error", "message": str(e)}
