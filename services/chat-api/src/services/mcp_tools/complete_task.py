"""
Complete Task MCP Tool for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module implements the complete_task MCP tool that marks tasks as completed
and publishes task.completed events to Kafka.
"""

import logging
from typing import Optional
from datetime import datetime

from pydantic import BaseModel, Field

from ...services.event_publisher import get_event_publisher
from ...config import settings


logger = logging.getLogger(__name__)


# ============================================================================
# Tool Input Schema
# ============================================================================

class CompleteTaskInput(BaseModel):
    """Input schema for complete_task tool."""

    task_id: str = Field(
        ...,
        min_length=1,
        description="Task ID to complete"
    )


# ============================================================================
# Tool Output Schema
# ============================================================================

class CompleteTaskOutput(BaseModel):
    """Output schema for complete_task tool."""

    status: str = Field(..., description="Execution status (success, error)")
    task_id: Optional[str] = Field(None, description="Completed task ID")
    message: str = Field(..., description="Human-readable message")
    completed_at: Optional[str] = Field(
        None,
        description="Completion timestamp (ISO 8601)"
    )
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Tool Implementation
# ============================================================================

async def complete_task(
    input_data: CompleteTaskInput,
    user_id: str,
    correlation_id: Optional[str] = None
) -> CompleteTaskOutput:
    """
    Mark a task as completed and publish task.completed event.

    This tool completes a task by publishing a task.completed event to Kafka.
    The Task Service will consume the event and update the task status.
    The Notification Service will cancel any pending reminders.

    Args:
        input_data: Tool input parameters
        user_id: User ID completing the task
        correlation_id: Optional correlation ID for tracing

    Returns:
        CompleteTaskOutput: Tool execution result
    """
    try:
        # Get current timestamp
        completed_at = datetime.utcnow().isoformat() + "Z"

        # Get event publisher
        publisher = get_event_publisher()

        # Publish task.completed event
        success = await publisher.publish_task_completed(
            task_id=input_data.task_id,
            user_id=user_id,
            completed_at=completed_at,
            correlation_id=correlation_id
        )

        if success:
            logger.info(
                f"Task completed: task_id={input_data.task_id}, "
                f"user_id={user_id}, completed_at={completed_at}"
            )

            return CompleteTaskOutput(
                status="success",
                task_id=input_data.task_id,
                message=f"Task marked as completed",
                completed_at=completed_at
            )
        else:
            logger.error(
                f"Failed to publish task.completed event: "
                f"task_id={input_data.task_id}"
            )

            return CompleteTaskOutput(
                status="error",
                message="Failed to complete task",
                error="Event publishing failed"
            )

    except Exception as e:
        logger.error(f"Error completing task: {str(e)}")

        return CompleteTaskOutput(
            status="error",
            message="An error occurred while completing the task",
            error=str(e)
        )


# ============================================================================
# Tool Metadata
# ============================================================================

TOOL_METADATA = {
    "name": "complete_task",
    "description": "Mark a task as completed",
    "input_schema": CompleteTaskInput.schema(),
    "output_schema": CompleteTaskOutput.schema(),
    "examples": [
        {
            "input": {
                "task_id": "task-1"
            },
            "output": {
                "status": "success",
                "task_id": "task-1",
                "message": "Task marked as completed",
                "completed_at": "2026-02-03T12:00:00Z"
            }
        }
    ]
}
