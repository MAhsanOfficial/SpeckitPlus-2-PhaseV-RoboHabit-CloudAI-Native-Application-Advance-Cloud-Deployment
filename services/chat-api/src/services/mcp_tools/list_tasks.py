"""
List Tasks MCP Tool for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module implements the list_tasks MCP tool that retrieves tasks
from the Task Service API.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from pydantic import BaseModel, Field

from ...config import settings


logger = logging.getLogger(__name__)


# ============================================================================
# Tool Input Schema
# ============================================================================

class ListTasksInput(BaseModel):
    """Input schema for list_tasks tool."""

    status: Optional[str] = Field(
        None,
        pattern="^(pending|in-progress|completed|cancelled)$",
        description="Filter by status"
    )
    priority: Optional[str] = Field(
        None,
        pattern="^(low|medium|high)$",
        description="Filter by priority"
    )
    tag: Optional[str] = Field(
        None,
        max_length=50,
        description="Filter by tag"
    )
    limit: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum number of tasks to return (1-100)"
    )
    offset: int = Field(
        default=0,
        ge=0,
        description="Offset for pagination"
    )


# ============================================================================
# Tool Output Schema
# ============================================================================

class TaskSummary(BaseModel):
    """Summary of a task."""

    task_id: str = Field(..., description="Task ID")
    title: str = Field(..., description="Task title")
    status: str = Field(..., description="Task status")
    priority: str = Field(..., description="Task priority")
    due_date: Optional[str] = Field(None, description="Due date (ISO 8601)")
    tags: List[str] = Field(default_factory=list, description="Task tags")
    created_at: str = Field(..., description="Creation timestamp")


class ListTasksOutput(BaseModel):
    """Output schema for list_tasks tool."""

    status: str = Field(..., description="Execution status (success, error)")
    tasks: List[TaskSummary] = Field(
        default_factory=list,
        description="List of tasks"
    )
    total: int = Field(default=0, description="Total number of tasks")
    message: str = Field(..., description="Human-readable message")
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Tool Implementation
# ============================================================================

async def list_tasks(
    input_data: ListTasksInput,
    user_id: str,
    correlation_id: Optional[str] = None
) -> ListTasksOutput:
    """
    List tasks for the current user.

    This tool retrieves tasks from the Task Service API (Phase II/III)
    with optional filtering by status, priority, and tags.

    Args:
        input_data: Tool input parameters
        user_id: User ID requesting tasks
        correlation_id: Optional correlation ID for tracing

    Returns:
        ListTasksOutput: Tool execution result with task list
    """
    try:
        # TODO: Call Task Service API (Phase II/III)
        # For now, return mock data

        logger.info(
            f"Listing tasks: user_id={user_id}, "
            f"status={input_data.status}, "
            f"priority={input_data.priority}, "
            f"tag={input_data.tag}"
        )

        # Mock tasks
        mock_tasks = [
            TaskSummary(
                task_id="task-1",
                title="Buy groceries",
                status="pending",
                priority="high",
                due_date="2026-02-05T17:00:00Z",
                tags=["shopping", "urgent"],
                created_at=datetime.utcnow().isoformat() + "Z"
            ),
            TaskSummary(
                task_id="task-2",
                title="Finish project report",
                status="in-progress",
                priority="high",
                due_date="2026-02-10T17:00:00Z",
                tags=["work"],
                created_at=datetime.utcnow().isoformat() + "Z"
            ),
            TaskSummary(
                task_id="task-3",
                title="Call dentist",
                status="pending",
                priority="medium",
                due_date=None,
                tags=["health"],
                created_at=datetime.utcnow().isoformat() + "Z"
            ),
        ]

        # Apply filters
        filtered_tasks = mock_tasks

        if input_data.status:
            filtered_tasks = [
                t for t in filtered_tasks
                if t.status == input_data.status
            ]

        if input_data.priority:
            filtered_tasks = [
                t for t in filtered_tasks
                if t.priority == input_data.priority
            ]

        if input_data.tag:
            filtered_tasks = [
                t for t in filtered_tasks
                if input_data.tag in t.tags
            ]

        # Apply pagination
        start = input_data.offset
        end = start + input_data.limit
        paginated_tasks = filtered_tasks[start:end]

        # Build message
        if paginated_tasks:
            message = f"Found {len(paginated_tasks)} task(s)"
        else:
            message = "No tasks found"

        return ListTasksOutput(
            status="success",
            tasks=paginated_tasks,
            total=len(filtered_tasks),
            message=message
        )

    except Exception as e:
        logger.error(f"Error listing tasks: {str(e)}")

        return ListTasksOutput(
            status="error",
            tasks=[],
            total=0,
            message="An error occurred while listing tasks",
            error=str(e)
        )


# ============================================================================
# Tool Metadata
# ============================================================================

TOOL_METADATA = {
    "name": "list_tasks",
    "description": "List tasks with optional filtering by status, priority, and tags",
    "input_schema": ListTasksInput.schema(),
    "output_schema": ListTasksOutput.schema(),
    "examples": [
        {
            "input": {
                "status": "pending",
                "priority": "high",
                "limit": 10
            },
            "output": {
                "status": "success",
                "tasks": [
                    {
                        "task_id": "task-1",
                        "title": "Buy groceries",
                        "status": "pending",
                        "priority": "high"
                    }
                ],
                "total": 1,
                "message": "Found 1 task(s)"
            }
        }
    ]
}
