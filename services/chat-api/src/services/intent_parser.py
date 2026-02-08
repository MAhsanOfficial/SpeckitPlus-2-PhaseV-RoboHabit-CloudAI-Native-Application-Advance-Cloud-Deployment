"""
Rule-based intent parser using spaCy.
Handles common task management patterns with high confidence.
"""
import re
from typing import Optional
import spacy
from dateparser import parse as parse_date

from ..models.intent import Intent, TaskIntent, IntentParseResult
from ..config import settings
from ..utils.logging import get_logger

logger = get_logger(__name__)


class RuleBasedIntentParser:
    """Rule-based intent parser for common task patterns."""
    
    def __init__(self):
        """Initialize spaCy model."""
        try:
            self.nlp = spacy.load(settings.spacy_model)
        except OSError:
            logger.warning("spacy_model_not_found", model=settings.spacy_model)
            self.nlp = None
    
    def parse(self, message: str) -> IntentParseResult:
        """
        Parse user message to extract intent and entities.
        
        Args:
            message: User message
        
        Returns:
            IntentParseResult with intent and task details
        """
        message_lower = message.lower().strip()
        
        # Detect action
        action, confidence = self._detect_action(message_lower)
        
        if action is None:
            return IntentParseResult(
                intent=Intent(name="unknown", confidence=0.0, entities={}),
                task_intent=None,
                raw_message=message,
                confidence_threshold_met=False,
            )
        
        # Extract entities based on action
        task_intent = self._extract_entities(message, message_lower, action)
        
        return IntentParseResult(
            intent=Intent(
                name=f"{action}_task",
                confidence=confidence,
                entities=task_intent.model_dump(exclude_none=True),
            ),
            task_intent=task_intent,
            raw_message=message,
            confidence_threshold_met=confidence >= settings.intent_confidence_threshold,
        )
    
    def _detect_action(self, message: str) -> tuple[Optional[str], float]:
        """Detect task action from message."""
        # Create patterns
        create_patterns = [
            r'\b(create|add|new|make)\s+(a\s+)?(task|todo|item)',
            r'\b(remind|remember)\s+me\s+to\b',
            r'\bto\s+do\b',
        ]
        
        update_patterns = [
            r'\b(update|change|modify|edit)\s+(task|todo)',
            r'\b(set|change)\s+(priority|due\s*date|status)',
            r'\b(mark|set)\s+as\s+(high|medium|low|urgent)',
        ]
        
        complete_patterns = [
            r'\b(complete|finish|done|mark\s+as\s+complete)\b',
            r'\b(mark|set)\s+as\s+done\b',
        ]
        
        delete_patterns = [
            r'\b(delete|remove|cancel)\s+(task|todo)',
        ]
        
        list_patterns = [
            r'\b(list|show|display|get)\s+(all\s+)?(tasks|todos)',
            r'\bwhat\s+(tasks|todos)\b',
            r'\bshow\s+me\s+(my\s+)?(tasks|todos)',
        ]
        
        search_patterns = [
            r'\b(search|find|filter)\s+(for\s+)?(tasks|todos)',
            r'\btasks?\s+(with|tagged|about)\b',
        ]
        
        # Check patterns
        for pattern in create_patterns:
            if re.search(pattern, message):
                return "create", 0.9
        
        for pattern in update_patterns:
            if re.search(pattern, message):
                return "update", 0.85
        
        for pattern in complete_patterns:
            if re.search(pattern, message):
                return "complete", 0.9
        
        for pattern in delete_patterns:
            if re.search(pattern, message):
                return "delete", 0.85
        
        for pattern in list_patterns:
            if re.search(pattern, message):
                return "list", 0.95
        
        for pattern in search_patterns:
            if re.search(pattern, message):
                return "search", 0.85
        
        return None, 0.0
    
    def _extract_entities(self, message: str, message_lower: str, action: str) -> TaskIntent:
        """Extract entities from message."""
        entities = TaskIntent(action=action)
        
        # Extract title (for create action)
        if action == "create":
            entities.title = self._extract_title(message, message_lower)
        
        # Extract priority
        entities.priority = self._extract_priority(message_lower)
        
        # Extract due date
        entities.due_date = self._extract_due_date(message)
        
        # Extract tags
        entities.tags = self._extract_tags(message)
        
        # Extract recurrence pattern
        entities.recurrence_pattern = self._extract_recurrence(message_lower)
        
        return entities
    
    def _extract_title(self, message: str, message_lower: str) -> Optional[str]:
        """Extract task title from create message."""
        # Remove action words
        patterns = [
            r'(?:create|add|new|make)\s+(?:a\s+)?(?:task|todo|item)\s+(?:to\s+)?(.+?)(?:\s+(?:by|before|on|at|with|for)\s+|$)',
            r'(?:remind|remember)\s+me\s+to\s+(.+?)(?:\s+(?:by|before|on|at|with|for)\s+|$)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message_lower)
            if match:
                title = match.group(1).strip()
                # Clean up title
                title = re.sub(r'\s+(high|medium|low)\s+priority', '', title)
                title = re.sub(r'\s+#\w+', '', title)
                return title[:200]  # Limit length
        
        return None
    
    def _extract_priority(self, message: str) -> Optional[str]:
        """Extract priority from message."""
        if re.search(r'\b(high|urgent|important)\b', message):
            return "high"
        elif re.search(r'\blow\b', message):
            return "low"
        elif re.search(r'\bmedium\b', message):
            return "medium"
        return None
    
    def _extract_due_date(self, message: str) -> Optional[str]:
        """Extract due date from message."""
        # Common date patterns
        date_patterns = [
            r'(?:by|before|on|at)\s+([^,\.]+?)(?:\s+at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)|$)',
            r'(?:tomorrow|today|tonight)',
            r'(?:next|this)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                date_str = match.group(0)
                parsed_date = parse_date(date_str)
                if parsed_date:
                    return parsed_date.isoformat()
        
        return None
    
    def _extract_tags(self, message: str) -> list[str]:
        """Extract hashtags from message."""
        tags = re.findall(r'#(\w+)', message)
        return tags[:10]  # Limit to 10 tags
    
    def _extract_recurrence(self, message: str) -> Optional[str]:
        """Extract recurrence pattern from message."""
        if re.search(r'\bevery\s+day\b', message):
            return "daily"
        elif re.search(r'\bevery\s+week\b', message):
            return "weekly"
        elif re.search(r'\bevery\s+month\b', message):
            return "monthly"
        elif re.search(r'\bevery\s+year\b', message):
            return "yearly"
        return None


# Global parser instance
rule_based_parser = RuleBasedIntentParser()
