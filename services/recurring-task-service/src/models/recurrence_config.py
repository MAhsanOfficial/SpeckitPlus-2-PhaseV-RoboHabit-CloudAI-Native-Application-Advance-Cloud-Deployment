"""
Recurrence Configuration Models for Recurring Task Service
Phase V Cloud-Native Todo Chatbot

This module defines Pydantic models for recurrence patterns and configurations.
"""

from datetime import datetime, time
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator


# ============================================================================
# Recurrence Pattern Enumeration
# ============================================================================

class RecurrencePattern(str, Enum):
    """Enumeration of supported recurrence patterns."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"
    CUSTOM = "custom"


# ============================================================================
# Recurrence Configuration Models
# ============================================================================

class DailyRecurrenceConfig(BaseModel):
    """Configuration for daily recurrence."""

    pattern: str = Field(default="daily", const=True)
    time: str = Field(..., description="Time of day (HH:MM format)")
    interval: int = Field(default=1, ge=1, le=365, description="Every N days")

    @validator("time")
    def validate_time(cls, v):
        """Validate time format."""
        try:
            time.fromisoformat(v)
        except ValueError:
            raise ValueError("time must be in HH:MM format")
        return v


class WeeklyRecurrenceConfig(BaseModel):
    """Configuration for weekly recurrence."""

    pattern: str = Field(default="weekly", const=True)
    days: List[str] = Field(
        ...,
        min_items=1,
        max_items=7,
        description="Days of week (monday, tuesday, etc.)"
    )
    time: str = Field(..., description="Time of day (HH:MM format)")
    interval: int = Field(default=1, ge=1, le=52, description="Every N weeks")

    @validator("days")
    def validate_days(cls, v):
        """Validate days of week."""
        valid_days = [
            "monday", "tuesday", "wednesday", "thursday",
            "friday", "saturday", "sunday"
        ]
        for day in v:
            if day.lower() not in valid_days:
                raise ValueError(f"Invalid day: {day}")
        return [day.lower() for day in v]

    @validator("time")
    def validate_time(cls, v):
        """Validate time format."""
        try:
            time.fromisoformat(v)
        except ValueError:
            raise ValueError("time must be in HH:MM format")
        return v


class MonthlyRecurrenceConfig(BaseModel):
    """Configuration for monthly recurrence."""

    pattern: str = Field(default="monthly", const=True)
    days: List[int] = Field(
        ...,
        min_items=1,
        max_items=31,
        description="Days of month (1-31)"
    )
    time: str = Field(..., description="Time of day (HH:MM format)")
    interval: int = Field(default=1, ge=1, le=12, description="Every N months")

    @validator("days")
    def validate_days(cls, v):
        """Validate days of month."""
        for day in v:
            if not 1 <= day <= 31:
                raise ValueError(f"Day must be between 1 and 31: {day}")
        return sorted(set(v))

    @validator("time")
    def validate_time(cls, v):
        """Validate time format."""
        try:
            time.fromisoformat(v)
        except ValueError:
            raise ValueError("time must be in HH:MM format")
        return v


class YearlyRecurrenceConfig(BaseModel):
    """Configuration for yearly recurrence."""

    pattern: str = Field(default="yearly", const=True)
    month: int = Field(..., ge=1, le=12, description="Month (1-12)")
    day: int = Field(..., ge=1, le=31, description="Day of month (1-31)")
    time: str = Field(..., description="Time of day (HH:MM format)")

    @validator("time")
    def validate_time(cls, v):
        """Validate time format."""
        try:
            time.fromisoformat(v)
        except ValueError:
            raise ValueError("time must be in HH:MM format")
        return v


class CustomRecurrenceConfig(BaseModel):
    """Configuration for custom cron-based recurrence."""

    pattern: str = Field(default="custom", const=True)
    cron: str = Field(..., description="Cron expression (5 fields: minute hour day month weekday)")

    @validator("cron")
    def validate_cron(cls, v):
        """Validate cron expression."""
        parts = v.split()
        if len(parts) != 5:
            raise ValueError("Cron expression must have 5 fields: minute hour day month weekday")
        return v


# ============================================================================
# Recurring Task Request/Response Models
# ============================================================================

class RecurringTaskCreateRequest(BaseModel):
    """Request model for creating a recurring task."""

    title: str = Field(..., min_length=1, max_length=200, description="Task title")
    description: Optional[str] = Field(None, max_length=2000, description="Task description")
    priority: str = Field(default="medium", pattern="^(low|medium|high)$", description="Task priority")
    tags: List[str] = Field(default_factory=list, max_items=10, description="Task tags")
    recurrence_pattern: str = Field(..., description="Recurrence pattern")
    recurrence_config: Dict[str, Any] = Field(..., description="Recurrence configuration")


class RecurringTaskCreateResponse(BaseModel):
    """Response model for creating a recurring task."""

    status: str = Field(..., description="Creation status (success, error)")
    recurring_task_id: Optional[str] = Field(None, description="Recurring task ID")
    message: str = Field(..., description="Status message")
    next_execution_time: Optional[datetime] = Field(None, description="Next execution time")
    error: Optional[str] = Field(None, description="Error message (if error)")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() + "Z"
        }


class RecurringTaskStopRequest(BaseModel):
    """Request model for stopping a recurring task."""

    recurring_task_id: str = Field(..., description="Recurring task ID to stop")


class RecurringTaskStopResponse(BaseModel):
    """Response model for stopping a recurring task."""

    status: str = Field(..., description="Stop status (success, error)")
    recurring_task_id: Optional[str] = Field(None, description="Recurring task ID")
    message: str = Field(..., description="Status message")
    error: Optional[str] = Field(None, description="Error message (if error)")


# ============================================================================
# Helper Functions
# ============================================================================

def parse_recurrence_config(
    pattern: str,
    config: Dict[str, Any]
) -> BaseModel:
    """
    Parse recurrence configuration into typed model.

    Args:
        pattern: Recurrence pattern
        config: Configuration dictionary

    Returns:
        Typed recurrence configuration model

    Raises:
        ValueError: If pattern is invalid or config is malformed
    """
    if pattern == "daily":
        return DailyRecurrenceConfig(**config)
    elif pattern == "weekly":
        return WeeklyRecurrenceConfig(**config)
    elif pattern == "monthly":
        return MonthlyRecurrenceConfig(**config)
    elif pattern == "yearly":
        return YearlyRecurrenceConfig(**config)
    elif pattern == "custom":
        return CustomRecurrenceConfig(**config)
    else:
        raise ValueError(f"Unknown recurrence pattern: {pattern}")
