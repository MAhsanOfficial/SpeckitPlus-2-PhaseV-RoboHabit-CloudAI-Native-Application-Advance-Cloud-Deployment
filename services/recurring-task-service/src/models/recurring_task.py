"""
RecurringTask SQLModel for Recurring Task Service
Phase V Cloud-Native Todo Chatbot

This module defines the SQLModel for recurring task templates stored in PostgreSQL.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import SQLModel, Field, Index, Column, JSON


class RecurringTask(SQLModel, table=True):
    """
    Recurring task template entity.

    Represents a template for generating task instances based on
    recurrence patterns (daily, weekly, monthly, yearly, custom cron).
    """

    __tablename__ = "recurring_tasks"

    # Primary Key
    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
        description="Recurring task ID"
    )

    # Template Attributes
    title: str = Field(
        nullable=False,
        max_length=200,
        description="Task title template"
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Task description template"
    )
    priority: str = Field(
        default="medium",
        max_length=20,
        description="Task priority (low, medium, high)"
    )
    tags: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Comma-separated tags"
    )

    # Recurrence Configuration
    recurrence_pattern: str = Field(
        nullable=False,
        max_length=20,
        description="Recurrence pattern (daily, weekly, monthly, yearly, custom)"
    )
    recurrence_config: str = Field(
        nullable=False,
        sa_column=Column(JSON),
        description="Recurrence configuration (JSON)"
    )

    # Scheduling
    next_execution_time: datetime = Field(
        nullable=False,
        index=True,
        description="Next time to create task instance"
    )
    last_execution_time: Optional[datetime] = Field(
        default=None,
        description="Last time task instance was created"
    )

    # Status
    is_active: bool = Field(
        default=True,
        index=True,
        description="Whether recurring task is active"
    )

    # Ownership
    user_id: UUID = Field(
        nullable=False,
        index=True,
        description="User ID who owns this recurring task"
    )

    # Temporal Attributes
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        description="Last update timestamp"
    )

    # Statistics
    instances_created: int = Field(
        default=0,
        description="Number of task instances created"
    )

    # Table Arguments
    __table_args__ = (
        Index("idx_recurring_tasks_user_id", "user_id"),
        Index("idx_recurring_tasks_next_execution", "next_execution_time"),
        Index("idx_recurring_tasks_active", "is_active"),
        Index("idx_recurring_tasks_active_next", "is_active", "next_execution_time"),
    )

    @property
    def is_due(self) -> bool:
        """Check if recurring task is due for execution."""
        return self.is_active and self.next_execution_time <= datetime.utcnow()

    def mark_executed(self, next_time: datetime) -> None:
        """
        Mark recurring task as executed and update next execution time.

        Args:
            next_time: Next execution time
        """
        self.last_execution_time = datetime.utcnow()
        self.next_execution_time = next_time
        self.instances_created += 1
        self.updated_at = datetime.utcnow()

    def deactivate(self) -> None:
        """Deactivate recurring task."""
        self.is_active = False
        self.updated_at = datetime.utcnow()

    def activate(self) -> None:
        """Activate recurring task."""
        self.is_active = True
        self.updated_at = datetime.utcnow()

    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat() + "Z",
            UUID: lambda v: str(v)
        }
