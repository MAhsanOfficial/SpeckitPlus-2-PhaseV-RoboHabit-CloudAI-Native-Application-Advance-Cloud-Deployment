"""
Hybrid intent parser combining rule-based and LLM approaches.
Uses rule-based parser first, falls back to LLM for low confidence.
"""
from ..models.intent import IntentParseResult
from ..config import settings
from ..utils.logging import get_logger
from .intent_parser import rule_based_parser
from .llm_parser import llm_parser

logger = get_logger(__name__)


class HybridIntentParser:
    """Hybrid parser using rule-based + LLM fallback."""
    
    def __init__(self):
        """Initialize hybrid parser."""
        self.rule_parser = rule_based_parser
        self.llm_parser = llm_parser
        self.confidence_threshold = settings.intent_confidence_threshold
    
    async def parse(self, message: str) -> IntentParseResult:
        """
        Parse message using hybrid approach.
        
        Args:
            message: User message
        
        Returns:
            IntentParseResult with best available parsing
        """
        # Try rule-based parser first
        rule_result = self.rule_parser.parse(message)
        
        logger.debug(
            "rule_based_parse",
            intent=rule_result.intent.name,
            confidence=rule_result.intent.confidence,
        )
        
        # If confidence is high enough, use rule-based result
        if rule_result.confidence_threshold_met:
            logger.info(
                "using_rule_based_result",
                intent=rule_result.intent.name,
                confidence=rule_result.intent.confidence,
            )
            return rule_result
        
        # Fall back to LLM parser
        logger.info(
            "falling_back_to_llm",
            rule_confidence=rule_result.intent.confidence,
            threshold=self.confidence_threshold,
        )
        
        llm_result = await self.llm_parser.parse(message)
        
        logger.info(
            "using_llm_result",
            intent=llm_result.intent.name,
            confidence=llm_result.intent.confidence,
        )
        
        return llm_result


# Global hybrid parser instance
hybrid_parser = HybridIntentParser()
