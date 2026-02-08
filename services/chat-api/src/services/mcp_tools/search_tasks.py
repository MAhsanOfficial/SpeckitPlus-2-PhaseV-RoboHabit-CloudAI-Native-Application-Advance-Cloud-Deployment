"""
Search Tasks MCP Tool for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module implements the search_tasks MCP tool that searches and filters tasks.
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

class SearchTasksInput(BaseModel):
    """Input schema for search_tasks tool."""

    keyword: Optional[str] = Field(
        None,
        max_length=200,
        description="Keyword to search in title and description"
    )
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
    tags: Optional[List[str]] = Field(
        None,
        max_items=10,
        description="Filter by tags (any match)"
    )
    due_date_from: Optional[str] = Field(
        None,
        description="Filter by due date from (ISO 8601)"
    )
    due_date_to: Optional[str] = Field(
        None,
        description="Filter by due date to (ISO 8601)"
    )
    sort_by: Optional[str] = Field(
        None,
        pattern="^(due_date|priority|created_at)$",
        description="Sort field"
    )
    sort_order: Optional[str] = Field(
        default="asc",
        pattern="^(asc|desc)$",
        description="Sort order"
    )
    limit: Optional[int] = Field(
        default=50,
        ge=1,
        le=100,
        description="Maximum number of results"
    )


# ============================================================================
# Tool Output Schema
# ============================================================================

class TaskResult(BaseModel):
    """Task result model."""

    task_id: str = Field(..., description="Task ID")
    title: str = Field(..., description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    status: str = Field(..., description="Task status")
    priority: str = Field(..., description="Task priority")
    tags: List[str] = Field(default_factory=list, description="Task tags")
    due_date: Optional[str] = Field(None, description="Due date (ISO 8601)")
    created_at: str = Field(..., description="Creation timestamp (ISO 8601)")


class SearchTasksOutput(BaseModel):
    """Output schema for search_tasks tool."""

    status: str = Field(..., description="Execution status (success, error)")
    tasks: List[TaskResult] = Field(
        default_factory=list,
        description="Matching tasks"
    )
    total_count: int = Field(..., description="Total number of matching tasks")
    message: str = Field(..., description="Human-readable message")
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Tool Implementation
# ============================================================================

async def search_tasks(
    input_data: SearchTasksInput,
    user_id: str,
    correlation_id: Optional[str] = None
) -> SearchTasksOutput:
    """
    Search and filter tasks.

    This tool searches tasks by keyword and filters by status, priority,
    tags, and due date range. Results can be sorted by various fields.

    Args:
        input_data: Tool input parameters
        user_id: User ID performing the search
        correlation_id: Optional correlation ID for tracing

    Returns:
        SearchTasksOutput: Tool execution result
    """
    try:
        # TODO: Query database with filters
        # For now, return mock data

        logger.info(
            f"Searching tasks: user_id={user_id}, "
            f"keyword={input_data.keyword}, status={input_data.status}, "
            f"priority={input_data.priority}, tags={input_data.tags}"
        )

        # Mock results
        tasks = []

        # In production, would:
        # 1. Query Dapr State Store or Task Service API
        # 2. Apply keyword filter (LIKE on title/description)
        # 3. Apply status filter
        # 4. Apply priority filter
        # 5. Apply tags filter (ANY match)
        # 6. Apply due date range filter
        # 7. Sort by specified field
        # 8. Limit results

        total_count = len(tasks)

        if total_count == 0:
            message = "No tasks found matching the search criteria"
        else:
            message = f"Found {total_count} task(s) matching the search criteria"

        return SearchTasksOutput(
            status="success",
            tasks=tasks,
            total_count=total_count,
            message=message
        )

    except Exception as e:
        logger.error(f"Error searching tasks: {str(e)}")

        return SearchTasksOutput(
            status="error",
            tasks=[],
            total_count=0,
            message="An error occurred while searching tasks",
            error=str(e)
        )


# ============================================================================
# Tool Metadata
# ============================================================================

TOOL_METADATA = {
    "name": "search_tasks",
    "description": "Search and filter tasks by keyword, status, priority, tags, and due date",
    "input_schema": SearchTasksInput.schema(),
    "output_schema": SearchTasksOutput.schema(),
    "examples": [
        {
            "input": {
                "keyword": "report",
                "status": "pending",
                "priority": "high",
                "sort_by": "due_date",
                "sort_order": "asc"
            },
            "output": {
                "status": "success",
                "tasks": [
                    {
                        "task_id": "task-123",
                        "title": "Submit quarterly report",
                        "status": "pending",
                        "priority": "high",
                        "due_date": "2026-02-10T17:00:00Z",
                        "created_at": "2026-02-01T10:00:00Z"
                    }
                ],
                "total_count": 1,
                "message": "Found 1 task(s) matching the search criteria"
            }
        }
    ]
}
