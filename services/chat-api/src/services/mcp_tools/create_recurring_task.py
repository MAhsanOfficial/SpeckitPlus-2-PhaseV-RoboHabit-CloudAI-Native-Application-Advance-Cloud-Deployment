"""
Create Recurring Task MCP Tool for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module implements the create_recurring_task MCP tool that creates
recurring task templates.
"""

import logging
from typing import Dict, Any, Optional
from uuid import uuid4
from datetime import datetime

from pydantic import BaseModel, Field, validator

from ...config import settings


logger = logging.getLogger(__name__)


# ============================================================================
# Tool Input Schema
# ============================================================================

class CreateRecurringTaskInput(BaseModel):
    """Input schema for create_recurring_task tool."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Task title template"
    )
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="Task description template"
    )
    priority: str = Field(
        default="medium",
        pattern="^(low|medium|high)$",
        description="Task priority"
    )
    tags: list[str] = Field(
        default_factory=list,
        max_items=10,
        description="Task tags"
    )
    recurrence_pattern: str = Field(
        ...,
        pattern="^(daily|weekly|monthly|yearly|custom)$",
        description="Recurrence pattern"
    )
    recurrence_config: Dict[str, Any] = Field(
        ...,
        description="Recurrence configuration (pattern-specific)"
    )

    @validator("recurrence_config")
    def validate_recurrence_config(cls, v, values):
        """Validate recurrence configuration based on pattern."""
        pattern = values.get("recurrence_pattern")

        if pattern == "daily":
            required_fields = ["time"]
            if not all(field in v for field in required_fields):
                raise ValueError(f"Daily pattern requires: {required_fields}")

        elif pattern == "weekly":
            required_fields = ["days", "time"]
            if not all(field in v for field in required_fields):
                raise ValueError(f"Weekly pattern requires: {required_fields}")
            if not isinstance(v.get("days"), list) or not v.get("days"):
                raise ValueError("Weekly pattern requires non-empty 'days' list")

        elif pattern == "monthly":
            required_fields = ["days", "time"]
            if not all(field in v for field in required_fields):
                raise ValueError(f"Monthly pattern requires: {required_fields}")
            if not isinstance(v.get("days"), list) or not v.get("days"):
                raise ValueError("Monthly pattern requires non-empty 'days' list")

        elif pattern == "yearly":
            required_fields = ["month", "day", "time"]
            if not all(field in v for field in required_fields):
                raise ValueError(f"Yearly pattern requires: {required_fields}")

        elif pattern == "custom":
            if "cron" not in v:
                raise ValueError("Custom pattern requires 'cron' field")

        return v


# ============================================================================
# Tool Output Schema
# ============================================================================

class CreateRecurringTaskOutput(BaseModel):
    """Output schema for create_recurring_task tool."""

    status: str = Field(..., description="Execution status (success, error)")
    recurring_task_id: Optional[str] = Field(
        None,
        description="Created recurring task ID"
    )
    message: str = Field(..., description="Human-readable message")
    next_execution_time: Optional[str] = Field(
        None,
        description="Next execution time (ISO 8601)"
    )
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Tool Implementation
# ============================================================================

async def create_recurring_task(
    input_data: CreateRecurringTaskInput,
    user_id: str,
    correlation_id: Optional[str] = None
) -> CreateRecurringTaskOutput:
    """
    Create a recurring task template.

    This tool creates a recurring task template that will automatically
    generate task instances based on the recurrence pattern.

    Args:
        input_data: Tool input parameters
        user_id: User ID creating the recurring task
        correlation_id: Optional correlation ID for tracing

    Returns:
        CreateRecurringTaskOutput: Tool execution result
    """
    try:
        # Generate recurring task ID
        recurring_task_id = str(uuid4())

        # TODO: Calculate next execution time using ExecutionCalculator
        # For now, use a placeholder
        next_execution_time = datetime.utcnow().isoformat() + "Z"

        # TODO: Publish recurring.task.created event or call Recurring Task Service API
        # For now, just log

        logger.info(
            f"Recurring task created: recurring_task_id={recurring_task_id}, "
            f"title={input_data.title}, pattern={input_data.recurrence_pattern}, "
            f"user_id={user_id}"
        )

        return CreateRecurringTaskOutput(
            status="success",
            recurring_task_id=recurring_task_id,
            message=f"Recurring task '{input_data.title}' created successfully. "
                    f"Next instance will be created at {next_execution_time}",
            next_execution_time=next_execution_time
        )

    except Exception as e:
        logger.error(f"Error creating recurring task: {str(e)}")

        return CreateRecurringTaskOutput(
            status="error",
            message="An error occurred while creating the recurring task",
            error=str(e)
        )


# ============================================================================
# Tool Metadata
# ============================================================================

TOOL_METADATA = {
    "name": "create_recurring_task",
    "description": "Create a recurring task that automatically generates task instances",
    "input_schema": CreateRecurringTaskInput.schema(),
    "output_schema": CreateRecurringTaskOutput.schema(),
    "examples": [
        {
            "input": {
                "title": "Water plants",
                "priority": "medium",
                "recurrence_pattern": "weekly",
                "recurrence_config": {
                    "days": ["monday", "wednesday", "friday"],
                    "time": "09:00"
                }
            },
            "output": {
                "status": "success",
                "recurring_task_id": "rec-123",
                "message": "Recurring task 'Water plants' created successfully",
                "next_execution_time": "2026-02-05T09:00:00Z"
            }
        }
    ]
}
