"""
ChatConversation SQLModel for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module defines the SQLModel for chat conversations stored in PostgreSQL.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID, uuid4

from sqlmodel import SQLModel, Field, Relationship, Index


class ChatConversation(SQLModel, table=True):
    """
    Chat conversation entity.

    Represents a conversation session between a user and the chatbot.
    Each conversation contains multiple messages.
    """

    __tablename__ = "chat_conversations"

    # Primary Key
    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
        description="Conversation ID"
    )

    # Ownership
    user_id: UUID = Field(
        nullable=False,
        index=True,
        description="User ID who owns this conversation"
    )

    # Conversation Metadata
    title: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Conversation title (auto-generated from first message)"
    )

    # Status
    is_active: bool = Field(
        default=True,
        index=True,
        description="Whether conversation is active"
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
    last_message_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        index=True,
        description="Last message timestamp"
    )

    # Relationships
    messages: List["ChatMessage"] = Relationship(
        back_populates="conversation",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )

    # Table Arguments
    __table_args__ = (
        Index("idx_chat_conversations_user_id", "user_id"),
        Index("idx_chat_conversations_last_message", "last_message_at"),
        Index("idx_chat_conversations_active", "is_active"),
    )

    def update_last_message_time(self) -> None:
        """Update last message timestamp to current time."""
        self.last_message_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def generate_title(self, first_message: str) -> None:
        """
        Generate conversation title from first message.

        Args:
            first_message: First user message in conversation
        """
        if not self.title:
            # Take first 50 characters of message as title
            self.title = first_message[:50]
            if len(first_message) > 50:
                self.title += "..."

    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat() + "Z",
            UUID: lambda v: str(v)
        }
