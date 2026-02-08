"""
Task Completed Event Handler for Notification Service
Phase V Cloud-Native Todo Chatbot

This module handles task.completed events and cancels pending reminders.
"""

import logging
from typing import Dict, Any

from ..services.scheduler import get_scheduler
from ..config import settings


logger = logging.getLogger(__name__)


async def handle_task_completed(event: Dict[str, Any]) -> Dict[str, str]:
    """
    Handle task.completed event.

    When a task is completed, cancel any pending reminders for that task.

    Args:
        event: Task completed event

    Returns:
        dict: Processing result
    """
    try:
        # Extract event data
        event_id = event.get("eventId")
        user_id = event.get("userId")
        data = event.get("data", {})

        task_id = data.get("taskId")
        completed_at = data.get("completedAt")

        logger.info(
            f"Processing task.completed event: "
            f"event_id={event_id}, task_id={task_id}, "
            f"user_id={user_id}, completed_at={completed_at}"
        )

        # Cancel reminders for this task
        scheduler = get_scheduler()
        cancelled_count = await scheduler.cancel_reminders_for_task(task_id)

        logger.info(
            f"Cancelled {cancelled_count} reminder(s) for completed task {task_id}"
        )

        return {
            "status": "success",
            "message": f"Cancelled {cancelled_count} reminder(s)",
            "cancelled_count": cancelled_count
        }

    except Exception as e:
        logger.error(f"Error handling task.completed event: {str(e)}")
        return {"status": "error", "message": str(e)}
