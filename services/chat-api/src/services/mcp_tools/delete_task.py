"""
Delete Task MCP Tool for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module implements the delete_task MCP tool that deletes tasks
and publishes task.deleted events to Kafka.
"""

import logging
from typing import Optional

from pydantic import BaseModel, Field

from ...services.event_publisher import get_event_publisher
from ...config import settings


logger = logging.getLogger(__name__)


# ============================================================================
# Tool Input Schema
# ============================================================================

class DeleteTaskInput(BaseModel):
    """Input schema for delete_task tool."""

    task_id: str = Field(
        ...,
        min_length=1,
        description="Task ID to delete"
    )


# ============================================================================
# Tool Output Schema
# ============================================================================

class DeleteTaskOutput(BaseModel):
    """Output schema for delete_task tool."""

    status: str = Field(..., description="Execution status (success, error)")
    task_id: Optional[str] = Field(None, description="Deleted task ID")
    message: str = Field(..., description="Human-readable message")
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Tool Implementation
# ============================================================================

async def delete_task(
    input_data: DeleteTaskInput,
    user_id: str,
    correlation_id: Optional[str] = None
) -> DeleteTaskOutput:
    """
    Delete a task and publish task.deleted event.

    This tool deletes a task by publishing a task.deleted event to Kafka.
    The Task Service will consume the event and delete the task.
    The Notification Service will cancel any pending reminders.

    Args:
        input_data: Tool input parameters
        user_id: User ID deleting the task
        correlation_id: Optional correlation ID for tracing

    Returns:
        DeleteTaskOutput: Tool execution result
    """
    try:
        # Get event publisher
        publisher = get_event_publisher()

        # Publish task.deleted event
        success = await publisher.publish_task_deleted(
            task_id=input_data.task_id,
            user_id=user_id,
            correlation_id=correlation_id
        )

        if success:
            logger.info(
                f"Task deleted: task_id={input_data.task_id}, "
                f"user_id={user_id}"
            )

            return DeleteTaskOutput(
                status="success",
                task_id=input_data.task_id,
                message=f"Task deleted successfully"
            )
        else:
            logger.error(
                f"Failed to publish task.deleted event: "
                f"task_id={input_data.task_id}"
            )

            return DeleteTaskOutput(
                status="error",
                message="Failed to delete task",
                error="Event publishing failed"
            )

    except Exception as e:
        logger.error(f"Error deleting task: {str(e)}")

        return DeleteTaskOutput(
            status="error",
            message="An error occurred while deleting the task",
            error=str(e)
        )


# ============================================================================
# Tool Metadata
# ============================================================================

TOOL_METADATA = {
    "name": "delete_task",
    "description": "Delete a task permanently",
    "input_schema": DeleteTaskInput.schema(),
    "output_schema": DeleteTaskOutput.schema(),
    "examples": [
        {
            "input": {
                "task_id": "task-1"
            },
            "output": {
                "status": "success",
                "task_id": "task-1",
                "message": "Task deleted successfully"
            }
        }
    ]
}
