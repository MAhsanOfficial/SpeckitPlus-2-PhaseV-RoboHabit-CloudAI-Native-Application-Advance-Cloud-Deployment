"""
ChatMessage SQLModel for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module defines the SQLModel for chat messages stored in PostgreSQL.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import SQLModel, Field, Relationship, Index, Column, JSON


class ChatMessage(SQLModel, table=True):
    """
    Chat message entity.

    Represents an individual message in a conversation.
    Messages can be from user, assistant, or system.
    """

    __tablename__ = "chat_messages"

    # Primary Key
    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
        description="Message ID"
    )

    # Conversation Reference
    conversation_id: UUID = Field(
        foreign_key="chat_conversations.id",
        nullable=False,
        index=True,
        description="Conversation ID"
    )

    # Message Content
    role: str = Field(
        nullable=False,
        max_length=20,
        description="Message role (user, assistant, system)"
    )
    content: str = Field(
        nullable=False,
        max_length=10000,
        description="Message content"
    )

    # Tool Invocation (if applicable)
    tool_invoked: Optional[str] = Field(
        default=None,
        max_length=100,
        description="MCP tool name that was invoked"
    )
    tool_input: Optional[dict] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Tool input parameters (JSON)"
    )
    tool_result: Optional[dict] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Tool execution result (JSON)"
    )

    # Temporal Attributes
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        index=True,
        description="Message timestamp"
    )

    # Relationships
    conversation: Optional["ChatConversation"] = Relationship(
        back_populates="messages"
    )

    # Table Arguments
    __table_args__ = (
        Index("idx_chat_messages_conversation_id", "conversation_id"),
        Index("idx_chat_messages_timestamp", "timestamp"),
        Index("idx_chat_messages_role", "role"),
    )

    @property
    def is_user_message(self) -> bool:
        """Check if message is from user."""
        return self.role == "user"

    @property
    def is_assistant_message(self) -> bool:
        """Check if message is from assistant."""
        return self.role == "assistant"

    @property
    def is_system_message(self) -> bool:
        """Check if message is from system."""
        return self.role == "system"

    @property
    def has_tool_invocation(self) -> bool:
        """Check if message includes tool invocation."""
        return self.tool_invoked is not None

    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat() + "Z",
            UUID: lambda v: str(v)
        }
