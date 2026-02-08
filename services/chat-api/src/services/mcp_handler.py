"""
MCP Tool Handler (Orchestrator) for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module provides the MCP tool handler that orchestrates tool invocation
based on parsed intents. It maps intents to tools and executes them.
"""

import logging
from typing import Dict, Any, Optional
from uuid import uuid4

from ..models.intent import IntentParsingResult, IntentType, validate_intent
from ..models.chat import ToolInvocation, ToolResult

# Import MCP tools
from .mcp_tools.create_task import create_task, CreateTaskInput
from .mcp_tools.update_task import update_task, UpdateTaskInput
from .mcp_tools.complete_task import complete_task, CompleteTaskInput
from .mcp_tools.delete_task import delete_task, DeleteTaskInput
from .mcp_tools.list_tasks import list_tasks, ListTasksInput


logger = logging.getLogger(__name__)


class MCPToolHandler:
    """
    MCP tool handler that orchestrates tool invocation.

    This class maps intents to MCP tools and executes them with proper
    error handling, logging, and performance tracking.
    """

    def __init__(self):
        """Initialize MCP tool handler."""
        # Map intents to tool functions
        self.tool_map = {
            IntentType.CREATE_TASK: self._handle_create_task,
            IntentType.UPDATE_TASK: self._handle_update_task,
            IntentType.COMPLETE_TASK: self._handle_complete_task,
            IntentType.DELETE_TASK: self._handle_delete_task,
            IntentType.LIST_TASKS: self._handle_list_tasks,
        }

    async def handle_intent(
        self,
        intent_result: IntentParsingResult,
        user_id: str,
        correlation_id: Optional[str] = None
    ) -> ToolResult:
        """
        Handle intent by invoking appropriate MCP tool.

        Args:
            intent_result: Intent parsing result
            user_id: User ID
            correlation_id: Optional correlation ID for tracing

        Returns:
            ToolResult: Tool execution result
        """
        import time
        start_time = time.time()

        try:
            # Validate intent has required entities
            validation = validate_intent(intent_result)

            if not validation.is_valid:
                logger.warning(
                    f"Intent validation failed: {validation.validation_errors}"
                )
                return ToolResult(
                    tool_name="validation",
                    status="error",
                    error=f"Missing required information: {', '.join(validation.missing_entities)}",
                    execution_time_ms=0
                )

            # Get tool handler
            handler = self.tool_map.get(intent_result.intent)

            if handler is None:
                logger.warning(f"No handler for intent: {intent_result.intent}")
                return ToolResult(
                    tool_name="unknown",
                    status="error",
                    error=f"I don't know how to handle that request yet",
                    execution_time_ms=0
                )

            # Generate correlation ID if not provided
            if correlation_id is None:
                correlation_id = str(uuid4())

            # Invoke tool handler
            logger.info(
                f"Invoking tool for intent: {intent_result.intent}, "
                f"user_id={user_id}, correlation_id={correlation_id}"
            )

            result = await handler(
                intent_result=intent_result,
                user_id=user_id,
                correlation_id=correlation_id
            )

            # Calculate execution time
            execution_time_ms = (time.time() - start_time) * 1000

            result.execution_time_ms = execution_time_ms

            logger.info(
                f"Tool execution completed: tool={result.tool_name}, "
                f"status={result.status}, time={execution_time_ms:.2f}ms"
            )

            return result

        except Exception as e:
            logger.error(f"Error handling intent: {str(e)}")

            execution_time_ms = (time.time() - start_time) * 1000

            return ToolResult(
                tool_name="error",
                status="error",
                error=f"An unexpected error occurred: {str(e)}",
                execution_time_ms=execution_time_ms
            )

    # ========================================================================
    # Tool Handlers
    # ========================================================================

    async def _handle_create_task(
        self,
        intent_result: IntentParsingResult,
        user_id: str,
        correlation_id: str
    ) -> ToolResult:
        """Handle create_task intent."""
        try:
            # Extract entities
            title_entity = intent_result.get_entity("task_title")
            description_entity = intent_result.get_entity("task_description")
            priority_entity = intent_result.get_entity("priority")
            due_date_entity = intent_result.get_entity("due_date")
            tag_entities = intent_result.get_entities("tag")

            # Build tool input
            tool_input = CreateTaskInput(
                title=title_entity.value if title_entity else "Untitled Task",
                description=description_entity.value if description_entity else None,
                priority=priority_entity.value if priority_entity else "medium",
                due_date=due_date_entity.value.isoformat() + "Z" if due_date_entity else None,
                tags=[e.value for e in tag_entities] if tag_entities else []
            )

            # Invoke tool
            output = await create_task(
                input_data=tool_input,
                user_id=user_id,
                correlation_id=correlation_id
            )

            return ToolResult(
                tool_name="create_task",
                status=output.status,
                result=output.dict() if output.status == "success" else None,
                error=output.error,
                execution_time_ms=0  # Will be set by caller
            )

        except Exception as e:
            logger.error(f"Error in create_task handler: {str(e)}")
            return ToolResult(
                tool_name="create_task",
                status="error",
                error=str(e),
                execution_time_ms=0
            )

    async def _handle_update_task(
        self,
        intent_result: IntentParsingResult,
        user_id: str,
        correlation_id: str
    ) -> ToolResult:
        """Handle update_task intent."""
        try:
            # Extract entities
            task_id_entity = intent_result.get_entity("task_id")
            title_entity = intent_result.get_entity("task_title")
            description_entity = intent_result.get_entity("task_description")
            priority_entity = intent_result.get_entity("priority")
            due_date_entity = intent_result.get_entity("due_date")
            tag_entities = intent_result.get_entities("tag")

            # Build tool input
            tool_input = UpdateTaskInput(
                task_id=task_id_entity.value if task_id_entity else "unknown",
                title=title_entity.value if title_entity else None,
                description=description_entity.value if description_entity else None,
                priority=priority_entity.value if priority_entity else None,
                due_date=due_date_entity.value.isoformat() + "Z" if due_date_entity else None,
                tags=[e.value for e in tag_entities] if tag_entities else None
            )

            # Invoke tool
            output = await update_task(
                input_data=tool_input,
                user_id=user_id,
                correlation_id=correlation_id
            )

            return ToolResult(
                tool_name="update_task",
                status=output.status,
                result=output.dict() if output.status == "success" else None,
                error=output.error,
                execution_time_ms=0
            )

        except Exception as e:
            logger.error(f"Error in update_task handler: {str(e)}")
            return ToolResult(
                tool_name="update_task",
                status="error",
                error=str(e),
                execution_time_ms=0
            )

    async def _handle_complete_task(
        self,
        intent_result: IntentParsingResult,
        user_id: str,
        correlation_id: str
    ) -> ToolResult:
        """Handle complete_task intent."""
        try:
            # Extract task ID
            task_id_entity = intent_result.get_entity("task_id")

            # Build tool input
            tool_input = CompleteTaskInput(
                task_id=task_id_entity.value if task_id_entity else "unknown"
            )

            # Invoke tool
            output = await complete_task(
                input_data=tool_input,
                user_id=user_id,
                correlation_id=correlation_id
            )

            return ToolResult(
                tool_name="complete_task",
                status=output.status,
                result=output.dict() if output.status == "success" else None,
                error=output.error,
                execution_time_ms=0
            )

        except Exception as e:
            logger.error(f"Error in complete_task handler: {str(e)}")
            return ToolResult(
                tool_name="complete_task",
                status="error",
                error=str(e),
                execution_time_ms=0
            )

    async def _handle_delete_task(
        self,
        intent_result: IntentParsingResult,
        user_id: str,
        correlation_id: str
    ) -> ToolResult:
        """Handle delete_task intent."""
        try:
            # Extract task ID
            task_id_entity = intent_result.get_entity("task_id")

            # Build tool input
            tool_input = DeleteTaskInput(
                task_id=task_id_entity.value if task_id_entity else "unknown"
            )

            # Invoke tool
            output = await delete_task(
                input_data=tool_input,
                user_id=user_id,
                correlation_id=correlation_id
            )

            return ToolResult(
                tool_name="delete_task",
                status=output.status,
                result=output.dict() if output.status == "success" else None,
                error=output.error,
                execution_time_ms=0
            )

        except Exception as e:
            logger.error(f"Error in delete_task handler: {str(e)}")
            return ToolResult(
                tool_name="delete_task",
                status="error",
                error=str(e),
                execution_time_ms=0
            )

    async def _handle_list_tasks(
        self,
        intent_result: IntentParsingResult,
        user_id: str,
        correlation_id: str
    ) -> ToolResult:
        """Handle list_tasks intent."""
        try:
            # Extract entities
            status_entity = intent_result.get_entity("status")
            priority_entity = intent_result.get_entity("priority")
            tag_entity = intent_result.get_entity("tag")

            # Build tool input
            tool_input = ListTasksInput(
                status=status_entity.value if status_entity else None,
                priority=priority_entity.value if priority_entity else None,
                tag=tag_entity.value if tag_entity else None,
                limit=10,
                offset=0
            )

            # Invoke tool
            output = await list_tasks(
                input_data=tool_input,
                user_id=user_id,
                correlation_id=correlation_id
            )

            return ToolResult(
                tool_name="list_tasks",
                status=output.status,
                result=output.dict() if output.status == "success" else None,
                error=output.error,
                execution_time_ms=0
            )

        except Exception as e:
            logger.error(f"Error in list_tasks handler: {str(e)}")
            return ToolResult(
                tool_name="list_tasks",
                status="error",
                error=str(e),
                execution_time_ms=0
            )


# Singleton instance
_mcp_handler: Optional[MCPToolHandler] = None


def get_mcp_handler() -> MCPToolHandler:
    """
    Get MCP tool handler singleton instance.

    Returns:
        MCPToolHandler: Handler instance
    """
    global _mcp_handler

    if _mcp_handler is None:
        _mcp_handler = MCPToolHandler()

    return _mcp_handler
