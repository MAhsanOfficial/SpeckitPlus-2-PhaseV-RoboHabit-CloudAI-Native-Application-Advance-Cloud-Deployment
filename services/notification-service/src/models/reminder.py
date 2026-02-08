"""
Reminder model for notification service.
Stores scheduled reminders for tasks.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import Field, SQLModel


class Reminder(SQLModel, table=True):
    """
    Reminder model for storing scheduled task reminders.
    
    Attributes:
        id: Unique reminder identifier
        task_id: Associated task ID
        user_id: User who owns the task
        reminder_time: When to send the reminder
        reminder_type: Type of reminder (before_due, overdue, custom)
        message: Reminder message to send
        sent: Whether reminder has been sent
        sent_at: When reminder was sent
        cancelled: Whether reminder was cancelled
        created_at: When reminder was created
        updated_at: When reminder was last updated
    """
    __tablename__ = "reminders"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    task_id: UUID = Field(index=True)
    user_id: UUID = Field(index=True)
    reminder_time: datetime = Field(index=True)
    reminder_type: str = Field(max_length=50)  # before_due, overdue, custom
    message: str
    sent: bool = Field(default=False)
    sent_at: Optional[datetime] = None
    cancelled: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
