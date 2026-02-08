"""
Task Updated Event Handler for Notification Service
Phase V Cloud-Native Todo Chatbot

This module handles task.updated events and reschedules reminders if due date changed.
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


async def handle_task_updated(event: Dict[str, Any]) -> Dict[str, str]:
    """
    Handle task.updated event.

    When a task's due date is updated, reschedule the reminder.

    Args:
        event: Task updated event

    Returns:
        dict: Processing result
    """
    try:
        # Extract event data
        event_id = event.get("eventId")
        user_id = event.get("userId")
        data = event.get("data", {})

        task_id = data.get("taskId")
        changed_fields = data.get("changedFields", [])
        new_values = data.get("newValues", {})

        logger.info(
            f"Processing task.updated event: "
            f"event_id={event_id}, task_id={task_id}, "
            f"user_id={user_id}, changed_fields={changed_fields}"
        )

        # Check if due date was changed
        if "due_date" not in changed_fields and "dueDate" not in changed_fields:
            logger.debug(f"Due date not changed for task {task_id}, skipping")
            return {"status": "skipped", "message": "Due date not changed"}

        # Get new due date
        new_due_date_str = new_values.get("due_date") or new_values.get("dueDate")

        if not new_due_date_str:
            # Due date was removed, cancel reminders
            scheduler = get_scheduler()
            cancelled_count = await scheduler.cancel_reminders_for_task(task_id)

            logger.info(
                f"Due date removed, cancelled {cancelled_count} reminder(s) "
                f"for task {task_id}"
            )

            return {
                "status": "success",
                "message": f"Cancelled {cancelled_count} reminder(s)",
                "cancelled_count": cancelled_count
            }

        # Parse new due date
        try:
            new_due_date = datetime.fromisoformat(
                new_due_date_str.replace("Z", "+00:00")
            )
        except (ValueError, AttributeError) as e:
            logger.error(
                f"Invalid due date format: {new_due_date_str}, error={str(e)}"
            )
            return {"status": "error", "message": "Invalid due date format"}

        # Cancel existing reminders
        scheduler = get_scheduler()
        cancelled_count = await scheduler.cancel_reminders_for_task(task_id)

        logger.info(
            f"Cancelled {cancelled_count} existing reminder(s) for task {task_id}"
        )

        # Calculate new reminder time
        reminder_advance_minutes = settings.reminder_default_advance_minutes
        reminder_time = new_due_date - timedelta(minutes=reminder_advance_minutes)

        # Check if reminder time is in the past
        if reminder_time < datetime.utcnow():
            logger.warning(
                f"New reminder time is in the past: {reminder_time}, "
                f"using current time + 5 minutes"
            )
            reminder_time = datetime.utcnow() + timedelta(minutes=5)

        # Create new reminder
        reminder = Reminder(
            id=uuid4(),
            task_id=task_id,
            user_id=user_id,
            reminder_time=reminder_time,
            reminder_type="due_date",
            status="scheduled",
            notification_channel=settings.webhook_enabled and "webhook" or "push",
            notification_message=f"Reminder: Task is due soon"
        )

        # Schedule new reminder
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
                f"Reminder rescheduled: reminder_id={reminder.id}, "
                f"task_id={task_id}, reminder_time={reminder_time}"
            )

            return {
                "status": "success",
                "message": "Reminder rescheduled",
                "reminder_id": str(reminder.id),
                "cancelled_count": cancelled_count
            }
        else:
            logger.error(f"Failed to reschedule reminder for task {task_id}")
            return {"status": "error", "message": "Failed to reschedule reminder"}

    except Exception as e:
        logger.error(f"Error handling task.updated event: {str(e)}")
        return {"status": "error", "message": str(e)}
