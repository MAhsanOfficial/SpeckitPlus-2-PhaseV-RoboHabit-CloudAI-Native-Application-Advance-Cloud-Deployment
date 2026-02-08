"""
Update Task MCP Tool for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module implements the update_task MCP tool that updates existing tasks
and publishes task.updated events to Kafka.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from pydantic import BaseModel, Field, validator

from ...services.event_publisher import get_event_publisher
from ...config import settings


logger = logging.getLogger(__name__)


# ============================================================================
# Tool Input Schema
# ============================================================================

class UpdateTaskInput(BaseModel):
    """Input schema for update_task tool."""

    task_id: str = Field(
        ...,
        min_length=1,
        description="Task ID to update"
    )
    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=200,
        description="New task title"
    )
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="New task description"
    )
    priority: Optional[str] = Field(
        None,
        pattern="^(low|medium|high)$",
        description="New task priority"
    )
    due_date: Optional[str] = Field(
        None,
        description="New due date (ISO 8601 format)"
    )
    tags: Optional[list[str]] = Field(
        None,
        max_items=10,
        description="New task tags"
    )

    @validator("due_date")
    def validate_due_date(cls, v):
        """Validate due date format."""
        if v:
            try:
                datetime.fromisoformat(v.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                raise ValueError("due_date must be in ISO 8601 format")
        return v


# ============================================================================
# Tool Output Schema
# ============================================================================

class UpdateTaskOutput(BaseModel):
    """Output schema for update_task tool."""

    status: str = Field(..., description="Execution status (success, error)")
    task_id: Optional[str] = Field(None, description="Updated task ID")
    message: str = Field(..., description="Human-readable message")
    changed_fields: list[str] = Field(
        default_factory=list,
        description="List of changed fields"
    )
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Tool Implementation
# ============================================================================

async def update_task(
    input_data: UpdateTaskInput,
    user_id: str,
    correlation_id: Optional[str] = None
) -> UpdateTaskOutput:
    """
    Update an existing task and publish task.updated event.

    This tool updates a task by publishing a task.updated event to Kafka.
    The Task Service will consume the event and update the task.

    Args:
        input_data: Tool input parameters
        user_id: User ID updating the task
        correlation_id: Optional correlation ID for tracing

    Returns:
        UpdateTaskOutput: Tool execution result
    """
    try:
        # Determine which fields are being updated
        changed_fields = []
        old_values = {}
        new_values = {}

        if input_data.title is not None:
            changed_fields.append("title")
            old_values["title"] = "Previous Title"  # Would fetch from DB
            new_values["title"] = input_data.title

        if input_data.description is not None:
            changed_fields.append("description")
            old_values["description"] = "Previous Description"
            new_values["description"] = input_data.description

        if input_data.priority is not None:
            changed_fields.append("priority")
            old_values["priority"] = "medium"  # Would fetch from DB
            new_values["priority"] = input_data.priority

        if input_data.due_date is not None:
            changed_fields.append("due_date")
            old_values["due_date"] = None
            new_values["due_date"] = input_data.due_date

        if input_data.tags is not None:
            changed_fields.append("tags")
            old_values["tags"] = []
            new_values["tags"] = input_data.tags

        if not changed_fields:
            return UpdateTaskOutput(
                status="error",
                message="No fields to update",
                error="At least one field must be provided"
            )

        # Get event publisher
        publisher = get_event_publisher()

        # Publish task.updated event
        success = await publisher.publish_task_updated(
            task_id=input_data.task_id,
            user_id=user_id,
            changed_fields=changed_fields,
            old_values=old_values,
            new_values=new_values,
            correlation_id=correlation_id
        )

        if success:
            logger.info(
                f"Task updated: task_id={input_data.task_id}, "
                f"changed_fields={changed_fields}, user_id={user_id}"
            )

            return UpdateTaskOutput(
                status="success",
                task_id=input_data.task_id,
                message=f"Task updated successfully",
                changed_fields=changed_fields
            )
        else:
            logger.error(
                f"Failed to publish task.updated event: "
                f"task_id={input_data.task_id}"
            )

            return UpdateTaskOutput(
                status="error",
                message="Failed to update task",
                error="Event publishing failed"
            )

    except Exception as e:
        logger.error(f"Error updating task: {str(e)}")

        return UpdateTaskOutput(
            status="error",
            message="An error occurred while updating the task",
            error=str(e)
        )


# ============================================================================
# Tool Metadata
# ============================================================================

TOOL_METADATA = {
    "name": "update_task",
    "description": "Update an existing task's title, description, priority, due date, or tags",
    "input_schema": UpdateTaskInput.schema(),
    "output_schema": UpdateTaskOutput.schema(),
    "examples": [
        {
            "input": {
                "task_id": "task-1",
                "priority": "high",
                "due_date": "2026-02-05T17:00:00Z"
            },
            "output": {
                "status": "success",
                "task_id": "task-1",
                "message": "Task updated successfully",
                "changed_fields": ["priority", "due_date"]
            }
        }
    ]
}
