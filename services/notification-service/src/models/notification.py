"""
Notification model for notification service.
Stores notification delivery records.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel


class NotificationChannel(str):
    """Notification delivery channels."""
    EMAIL = "email"
    PUSH = "push"
    SMS = "sms"
    IN_APP = "in_app"


class NotificationStatus(str):
    """Notification delivery status."""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    DELIVERED = "delivered"


class Notification(BaseModel):
    """
    Notification model for tracking notification delivery.
    
    Attributes:
        id: Unique notification identifier
        user_id: User to notify
        task_id: Associated task ID (optional)
        reminder_id: Associated reminder ID (optional)
        channel: Delivery channel (email, push, sms, in_app)
        title: Notification title
        message: Notification message
        status: Delivery status
        sent_at: When notification was sent
        delivered_at: When notification was delivered
        error_message: Error message if delivery failed
        metadata: Additional metadata
        created_at: When notification was created
    """
    id: UUID = uuid4()
    user_id: UUID
    task_id: Optional[UUID] = None
    reminder_id: Optional[UUID] = None
    channel: str = NotificationChannel.PUSH
    title: str
    message: str
    status: str = NotificationStatus.PENDING
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: dict = {}
    created_at: datetime = datetime.utcnow()
