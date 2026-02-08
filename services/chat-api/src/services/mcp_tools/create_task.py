"""
MCP tool for creating tasks.
Publishes task.created event to Kafka.
"""
import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from ...config import settings
from ...models.events import TaskCreatedEventData, EventMetadata
from ...services.event_publisher import BaseEvent, event_publisher
from ...utils.logging import get_logger

logger = get_logger(__name__)


class CreateTaskInput(BaseModel):
    """Input schema for create_task tool."""
    title: str = Field(..., min_length=1, max_length=200, description="Task title")
    description: Optional[str] = Field(None, max_length=2000, description="Task description")
    priority: str = Field(default="medium", pattern="^(low|medium|high)$", description="Task priority")
    due_date: Optional[str] = Field(None, description="Due date (ISO 8601)")
    tags: list[str] = Field(default_factory=list, max_items=10, description="Task tags")
    recurrence_pattern: Optional[str] = Field(None, description="Recurrence pattern")


class CreateTaskOutput(BaseModel):
    """Output schema for create_task tool."""
    task_id: str
    title: str
    status: str
    message: str


async def create_task(
    input_data: CreateTaskInput,
    user_id: str,
    correlation_id: Optional[str] = None,
) -> CreateTaskOutput:
    """
    Create a new task and publish task.created event.
    
    Args:
        input_data: Task creation data
        user_id: User ID
        correlation_id: Optional correlation ID for tracing
    
    Returns:
        CreateTaskOutput with task details
    """
    # Generate task ID
    task_id = str(uuid.uuid4())
    
    # Generate correlation ID if not provided
    if correlation_id is None:
        correlation_id = str(uuid.uuid4())
    
    # Create event data
    event_data = TaskCreatedEventData(
        task_id=task_id,
        title=input_data.title,
        description=input_data.description,
        priority=input_data.priority,
        due_date=input_data.due_date,
        tags=input_data.tags,
        recurrence_pattern=input_data.recurrence_pattern,
    )
    
    # Create event
    event = BaseEvent(
        event_type="task.created",
        user_id=user_id,
        data=event_data.model_dump(exclude_none=True),
        metadata={
            "correlation_id": correlation_id,
            "causation_id": correlation_id,
        },
    )
    
    # Publish event
    await event_publisher.publish(
        event=event,
        topic=settings.topic_task_events,
    )
    
    logger.info(
        "task_created",
        task_id=task_id,
        title=input_data.title,
        user_id=user_id,
    )
    
    return CreateTaskOutput(
        task_id=task_id,
        title=input_data.title,
        status="pending",
        message=f"Task '{input_data.title}' created successfully",
    )
