"""
LLM-based intent parser using Claude API.
Handles ambiguous and complex commands with high accuracy.
"""
import json
from typing import Optional
from anthropic import Anthropic

from ..models.intent import Intent, TaskIntent, IntentParseResult
from ..config import settings
from ..utils.logging import get_logger

logger = get_logger(__name__)


class LLMIntentParser:
    """LLM-based intent parser using Claude API."""
    
    def __init__(self):
        """Initialize Claude client."""
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model
        self.max_tokens = settings.claude_max_tokens
    
    async def parse(self, message: str) -> IntentParseResult:
        """
        Parse user message using Claude API.
        
        Args:
            message: User message
        
        Returns:
            IntentParseResult with intent and task details
        """
        try:
            # Create prompt for Claude
            system_prompt = self._create_system_prompt()
            user_prompt = self._create_user_prompt(message)
            
            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ],
            )
            
            # Parse response
            result_text = response.content[0].text
            result_data = json.loads(result_text)
            
            # Create intent result
            task_intent = TaskIntent(**result_data["task_intent"])
            
            return IntentParseResult(
                intent=Intent(
                    name=result_data["intent_name"],
                    confidence=result_data["confidence"],
                    entities=task_intent.model_dump(exclude_none=True),
                ),
                task_intent=task_intent,
                raw_message=message,
                confidence_threshold_met=result_data["confidence"] >= settings.intent_confidence_threshold,
            )
        
        except Exception as e:
            logger.error("llm_parse_failed", error=str(e), message=message)
            return IntentParseResult(
                intent=Intent(name="unknown", confidence=0.0, entities={}),
                task_intent=None,
                raw_message=message,
                confidence_threshold_met=False,
            )
    
    def _create_system_prompt(self) -> str:
        """Create system prompt for Claude."""
        return """You are a task management intent parser. Parse user messages to extract task management intents and entities.

Available actions:
- create: Create a new task
- update: Update an existing task
- complete: Mark a task as complete
- delete: Delete a task
- list: List all tasks
- search: Search for tasks

Extract these entities when present:
- title: Task title (for create)
- description: Task description
- priority: low, medium, or high
- due_date: ISO 8601 datetime
- tags: List of tags
- status: pending, in-progress, completed
- task_id: Task ID (for update/delete/complete)
- recurrence_pattern: daily, weekly, monthly, yearly
- search_query: Search keywords
- filters: Search filters (priority, status, tags, due_date)

Return JSON with this structure:
{
  "intent_name": "create_task",
  "confidence": 0.95,
  "task_intent": {
    "action": "create",
    "title": "buy groceries",
    "priority": "medium",
    "due_date": "2026-02-04T17:00:00Z",
    "tags": ["shopping"]
  }
}

Be precise with confidence scores (0.0-1.0). Use 0.9+ for clear intents, 0.7-0.9 for somewhat clear, <0.7 for ambiguous."""
    
    def _create_user_prompt(self, message: str) -> str:
        """Create user prompt for Claude."""
        return f"""Parse this user message and extract the task management intent:

Message: "{message}"

Return only the JSON response, no additional text."""


# Global LLM parser instance
llm_parser = LLMIntentParser()
