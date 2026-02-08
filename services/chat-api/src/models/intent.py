"""
Intent models for Chat API service.
Defines intent classification and entity extraction models.
"""
from typing import Any, Optional
from pydantic import BaseModel, Field


class Intent(BaseModel):
    """Intent classification result."""
    name: str = Field(..., description="Intent name")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    entities: dict[str, Any] = Field(default_factory=dict, description="Extracted entities")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "create_task",
                "confidence": 0.95,
                "entities": {
                    "title": "buy groceries",
                    "due_date": "2026-02-04T17:00:00Z",
                    "priority": "medium",
                    "tags": ["shopping"]
                }
            }
        }


class TaskIntent(BaseModel):
    """Task-specific intent with extracted entities."""
    action: str = Field(..., description="Task action (create, update, delete, list, search)")
    title: Optional[str] = Field(None, description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    priority: Optional[str] = Field(None, description="Task priority (low, medium, high)")
    due_date: Optional[str] = Field(None, description="Due date (ISO 8601)")
    tags: list[str] = Field(default_factory=list, description="Task tags")
    status: Optional[str] = Field(None, description="Task status")
    task_id: Optional[str] = Field(None, description="Task ID for update/delete")
    recurrence_pattern: Optional[str] = Field(None, description="Recurrence pattern")
    search_query: Optional[str] = Field(None, description="Search query")
    filters: dict[str, Any] = Field(default_factory=dict, description="Search filters")
    
    class Config:
        json_schema_extra = {
            "example": {
                "action": "create",
                "title": "buy groceries",
                "priority": "medium",
                "due_date": "2026-02-04T17:00:00Z",
                "tags": ["shopping"]
            }
        }


class IntentParseResult(BaseModel):
    """Result of intent parsing."""
    intent: Intent
    task_intent: Optional[TaskIntent] = None
    raw_message: str
    confidence_threshold_met: bool
    
    class Config:
        json_schema_extra = {
            "example": {
                "intent": {
                    "name": "create_task",
                    "confidence": 0.95,
                    "entities": {}
                },
                "task_intent": {
                    "action": "create",
                    "title": "buy groceries"
                },
                "raw_message": "Create a task to buy groceries",
                "confidence_threshold_met": True
            }
        }
