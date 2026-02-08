"""
Chat message models for Chat API service.
Defines request/response models for chat endpoints.
"""
from typing import Optional
from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    """Request model for chat message."""
    message: str = Field(..., min_length=1, max_length=1000, description="User message")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Create a task to buy groceries tomorrow at 5pm",
                "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }


class ChatMessageResponse(BaseModel):
    """Response model for chat message."""
    message: str = Field(..., description="Assistant response")
    conversation_id: str = Field(..., description="Conversation ID")
    intent: Optional[str] = Field(None, description="Detected intent")
    confidence: Optional[float] = Field(None, description="Intent confidence score")
    tool_invoked: Optional[str] = Field(None, description="MCP tool invoked")
    tool_result: Optional[dict] = Field(None, description="Tool execution result")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "I've created a task 'buy groceries' with due date tomorrow at 5pm.",
                "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
                "intent": "create_task",
                "confidence": 0.95,
                "tool_invoked": "create_task",
                "tool_result": {
                    "task_id": "abc123",
                    "title": "buy groceries",
                    "due_date": "2026-02-04T17:00:00Z"
                }
            }
        }


class ConversationListResponse(BaseModel):
    """Response model for conversation list."""
    conversations: list[dict] = Field(..., description="List of conversations")
    total: int = Field(..., description="Total number of conversations")
    
    class Config:
        json_schema_extra = {
            "example": {
                "conversations": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "title": "Task Management",
                        "last_message_at": "2026-02-03T12:00:00Z",
                        "message_count": 5
                    }
                ],
                "total": 1
            }
        }


class ConversationDetailResponse(BaseModel):
    """Response model for conversation detail."""
    id: str = Field(..., description="Conversation ID")
    title: Optional[str] = Field(None, description="Conversation title")
    messages: list[dict] = Field(..., description="List of messages")
    created_at: str = Field(..., description="Creation timestamp")
    last_message_at: str = Field(..., description="Last message timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "title": "Task Management",
                "messages": [
                    {
                        "role": "user",
                        "content": "Create a task to buy groceries",
                        "timestamp": "2026-02-03T12:00:00Z"
                    },
                    {
                        "role": "assistant",
                        "content": "I've created the task 'buy groceries'.",
                        "timestamp": "2026-02-03T12:00:01Z"
                    }
                ],
                "created_at": "2026-02-03T12:00:00Z",
                "last_message_at": "2026-02-03T12:00:01Z"
            }
        }
