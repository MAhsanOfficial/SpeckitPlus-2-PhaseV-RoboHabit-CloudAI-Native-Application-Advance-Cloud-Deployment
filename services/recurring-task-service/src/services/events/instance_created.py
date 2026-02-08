"""
Instance Created Event Publisher for Recurring Task Service
Phase V Cloud-Native Todo Chatbot

This module publishes recurring.instance.created events to Kafka via Dapr Pub/Sub.
"""

import logging
from typing import Optional, List
from uuid import uuid4
from datetime import datetime

from ...config import settings


logger = logging.getLogger(__name__)


async def publish_instance_created(
    task_id: str,
    recurring_task_id: str,
    user_id: str,
    title: str,
    due_date: str,
    next_execution_time: str,
    description: Optional[str] = None,
    priority: str = "medium",
    tags: Optional[List[str]] = None,
    correlation_id: Optional[str] = None
) -> bool:
    """
    Publish recurring.instance.created event.

    Args:
        task_id: Task instance ID
        recurring_task_id: Recurring task template ID
        user_id: User ID
        title: Task title
        due_date: Task due date (ISO 8601)
        next_execution_time: Next execution time (ISO 8601)
        description: Optional task description
        priority: Task priority
        tags: Optional task tags
        correlation_id: Optional correlation ID

    Returns:
        bool: True if published successfully
    """
    try:
        # TODO: Implement Dapr Pub/Sub publishing
        # For now, just log the event

        event = {
            "eventId": str(uuid4()),
            "eventType": "recurring.instance.created",
            "eventVersion": "1.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "source": settings.app_name,
            "userId": user_id,
            "data": {
                "taskId": task_id,
                "recurringTaskId": recurring_task_id,
                "title": title,
                "description": description,
                "priority": priority,
                "tags": tags or [],
                "dueDate": due_date,
                "nextExecutionTime": next_execution_time
            },
            "metadata": {
                "correlationId": correlation_id or str(uuid4()),
                "causationId": str(uuid4())
            }
        }

        logger.info(
            f"Publishing recurring.instance.created event: "
            f"task_id={task_id}, recurring_task_id={recurring_task_id}"
        )

        # In production, would publish via Dapr:
        # dapr_client = get_dapr_client()
        # await dapr_client.publish_event(
        #     topic=settings.topic_recurring_task_events,
        #     data=event
        # )

        return True

    except Exception as e:
        logger.error(f"Error publishing instance.created event: {str(e)}")
        return False
