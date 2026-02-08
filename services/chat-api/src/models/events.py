"""
Event schema models for Chat API service.
Defines all domain events published by the service.
"""
from typing import Any, Optional
from pydantic import BaseModel, Field


class TaskCreatedEventData(BaseModel):
    """Data payload for task.created event."""
    task_id: str
    title: str
    description: Optional[str] = None
    priority: str = "medium"
    due_date: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    recurrence_pattern: Optional[str] = None


class TaskUpdatedEventData(BaseModel):
    """Data payload for task.updated event."""
    task_id: str
    changed_fields: list[str]
    old_values: dict[str, Any]
    new_values: dict[str, Any]


class TaskCompletedEventData(BaseModel):
    """Data payload for task.completed event."""
    task_id: str
    completed_at: str


class TaskDeletedEventData(BaseModel):
    """Data payload for task.deleted event."""
    task_id: str


class EventMetadata(BaseModel):
    """Metadata for all events."""
    correlation_id: str
    causation_id: str
