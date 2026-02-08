"""
Chat API endpoints for natural language task management.
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from ..middleware.auth import CurrentUser, get_current_user
from ..models.chat import ChatMessageRequest, ChatMessageResponse
from ..services.hybrid_parser import hybrid_parser
from ..services.mcp_tools.create_task import create_task, CreateTaskInput
from ..utils.logging import get_logger

router = APIRouter(prefix="/api/chat", tags=["chat"])
logger = get_logger(__name__)


@router.post(
    "",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Send chat message",
    description="Process natural language chat message for task management",
)
async def send_message(
    request: ChatMessageRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ChatMessageResponse:
    """
    Process chat message and execute task operations.
    
    Args:
        request: Chat message request
        current_user: Authenticated user
    
    Returns:
        ChatMessageResponse with assistant reply
    """
    try:
        # Parse intent
        parse_result = await hybrid_parser.parse(request.message)
        
        if not parse_result.confidence_threshold_met:
            return ChatMessageResponse(
                message="I'm not sure what you want to do. Could you rephrase that?",
                conversation_id=request.conversation_id or str(uuid.uuid4()),
                intent=parse_result.intent.name,
                confidence=parse_result.intent.confidence,
            )
        
        # Generate conversation ID if not provided
        conversation_id = request.conversation_id or str(uuid.uuid4())
        
        # Execute action based on intent
        if parse_result.task_intent and parse_result.task_intent.action == "create":
            # Create task
            tool_input = CreateTaskInput(
                title=parse_result.task_intent.title or "Untitled Task",
                description=parse_result.task_intent.description,
                priority=parse_result.task_intent.priority or "medium",
                due_date=parse_result.task_intent.due_date,
                tags=parse_result.task_intent.tags,
                recurrence_pattern=parse_result.task_intent.recurrence_pattern,
            )
            
            tool_result = await create_task(
                input_data=tool_input,
                user_id=current_user.user_id,
            )
            
            # Generate response message
            response_message = f"I've created a task '{tool_result.title}'"
            if tool_input.due_date:
                response_message += f" with due date {tool_input.due_date}"
            if tool_input.priority != "medium":
                response_message += f" (priority: {tool_input.priority})"
            response_message += "."
            
            return ChatMessageResponse(
                message=response_message,
                conversation_id=conversation_id,
                intent=parse_result.intent.name,
                confidence=parse_result.intent.confidence,
                tool_invoked="create_task",
                tool_result=tool_result.model_dump(),
            )
        
        elif parse_result.task_intent and parse_result.task_intent.action == "list":
            # List tasks (placeholder - would query database)
            return ChatMessageResponse(
                message="Here are your tasks: (list functionality to be implemented)",
                conversation_id=conversation_id,
                intent=parse_result.intent.name,
                confidence=parse_result.intent.confidence,
                tool_invoked="list_tasks",
            )
        
        else:
            # Other actions (placeholder)
            return ChatMessageResponse(
                message=f"I understand you want to {parse_result.task_intent.action} a task. This feature is coming soon!",
                conversation_id=conversation_id,
                intent=parse_result.intent.name,
                confidence=parse_result.intent.confidence,
            )
    
    except Exception as e:
        logger.error("chat_message_failed", error=str(e), user_id=current_user.user_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process message",
        )


@router.get(
    "/conversations",
    summary="List conversations",
    description="Get list of user's chat conversations",
)
async def list_conversations(
    current_user: CurrentUser = Depends(get_current_user),
):
    """List user's conversations (placeholder)."""
    return {
        "conversations": [],
        "total": 0,
        "message": "Conversation history feature coming soon",
    }


@router.get(
    "/conversations/{conversation_id}",
    summary="Get conversation detail",
    description="Get detailed conversation history",
)
async def get_conversation(
    conversation_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    """Get conversation detail (placeholder)."""
    return {
        "id": conversation_id,
        "messages": [],
        "message": "Conversation detail feature coming soon",
    }
