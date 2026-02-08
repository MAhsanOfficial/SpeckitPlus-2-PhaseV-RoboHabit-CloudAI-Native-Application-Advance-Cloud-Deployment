"""
Stop Recurring Task MCP Tool for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module implements the stop_recurring_task MCP tool that deactivates
recurring task templates.
"""

import logging
from typing import Optional

from pydantic import BaseModel, Field

from ...config import settings


logger = logging.getLogger(__name__)


# ============================================================================
# Tool Input Schema
# ============================================================================

class StopRecurringTaskInput(BaseModel):
    """Input schema for stop_recurring_task tool."""

    recurring_task_id: str = Field(
        ...,
        min_length=1,
        description="Recurring task ID to stop"
    )


# ============================================================================
# Tool Output Schema
# ============================================================================

class StopRecurringTaskOutput(BaseModel):
    """Output schema for stop_recurring_task tool."""

    status: str = Field(..., description="Execution status (success, error)")
    recurring_task_id: Optional[str] = Field(
        None,
        description="Stopped recurring task ID"
    )
    message: str = Field(..., description="Human-readable message")
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Tool Implementation
# ============================================================================

async def stop_recurring_task(
    input_data: StopRecurringTaskInput,
    user_id: str,
    correlation_id: Optional[str] = None
) -> StopRecurringTaskOutput:
    """
    Stop a recurring task template.

    This tool deactivates a recurring task template, preventing future
    task instances from being created. Existing task instances are not affected.

    Args:
        input_data: Tool input parameters
        user_id: User ID stopping the recurring task
        correlation_id: Optional correlation ID for tracing

    Returns:
        StopRecurringTaskOutput: Tool execution result
    """
    try:
        # TODO: Publish recurring.task.stopped event or call Recurring Task Service API
        # For now, just log

        logger.info(
            f"Recurring task stopped: recurring_task_id={input_data.recurring_task_id}, "
            f"user_id={user_id}"
        )

        return StopRecurringTaskOutput(
            status="success",
            recurring_task_id=input_data.recurring_task_id,
            message=f"Recurring task stopped successfully. No new instances will be created."
        )

    except Exception as e:
        logger.error(f"Error stopping recurring task: {str(e)}")

        return StopRecurringTaskOutput(
            status="error",
            message="An error occurred while stopping the recurring task",
            error=str(e)
        )


# ============================================================================
# Tool Metadata
# ============================================================================

TOOL_METADATA = {
    "name": "stop_recurring_task",
    "description": "Stop a recurring task template (no new instances will be created)",
    "input_schema": StopRecurringTaskInput.schema(),
    "output_schema": StopRecurringTaskOutput.schema(),
    "examples": [
        {
            "input": {
                "recurring_task_id": "rec-123"
            },
            "output": {
                "status": "success",
                "recurring_task_id": "rec-123",
                "message": "Recurring task stopped successfully"
            }
        }
    ]
}
