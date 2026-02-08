"""
Recurrence Pattern Parser for Recurring Task Service
Phase V Cloud-Native Todo Chatbot

This module provides parsing and validation for recurrence patterns.
"""

import logging
from datetime import datetime, timedelta, time
from typing import Optional, Dict, Any

from croniter import croniter

from ..models.recurrence_config import (
    parse_recurrence_config,
    DailyRecurrenceConfig,
    WeeklyRecurrenceConfig,
    MonthlyRecurrenceConfig,
    YearlyRecurrenceConfig,
    CustomRecurrenceConfig,
)


logger = logging.getLogger(__name__)


class RecurrenceParser:
    """
    Recurrence pattern parser.

    This class parses and validates recurrence patterns and configurations,
    ensuring they are well-formed and can be used for scheduling.
    """

    def __init__(self):
        """Initialize recurrence parser."""
        self.weekday_map = {
            "monday": 0,
            "tuesday": 1,
            "wednesday": 2,
            "thursday": 3,
            "friday": 4,
            "saturday": 5,
            "sunday": 6,
        }

    def parse_and_validate(
        self,
        pattern: str,
        config: Dict[str, Any]
    ) -> bool:
        """
        Parse and validate recurrence configuration.

        Args:
            pattern: Recurrence pattern
            config: Configuration dictionary

        Returns:
            bool: True if valid

        Raises:
            ValueError: If configuration is invalid
        """
        try:
            # Parse configuration into typed model
            parsed_config = parse_recurrence_config(pattern, config)

            # Additional validation based on pattern
            if pattern == "daily":
                self._validate_daily(parsed_config)
            elif pattern == "weekly":
                self._validate_weekly(parsed_config)
            elif pattern == "monthly":
                self._validate_monthly(parsed_config)
            elif pattern == "yearly":
                self._validate_yearly(parsed_config)
            elif pattern == "custom":
                self._validate_custom(parsed_config)

            logger.info(f"Recurrence configuration validated: pattern={pattern}")

            return True

        except Exception as e:
            logger.error(f"Invalid recurrence configuration: {str(e)}")
            raise ValueError(f"Invalid recurrence configuration: {str(e)}")

    def _validate_daily(self, config: DailyRecurrenceConfig) -> None:
        """Validate daily recurrence configuration."""
        # Time format already validated by Pydantic
        # Interval already validated by Pydantic (1-365)
        pass

    def _validate_weekly(self, config: WeeklyRecurrenceConfig) -> None:
        """Validate weekly recurrence configuration."""
        # Days and time already validated by Pydantic
        # Interval already validated by Pydantic (1-52)
        pass

    def _validate_monthly(self, config: MonthlyRecurrenceConfig) -> None:
        """Validate monthly recurrence configuration."""
        # Days and time already validated by Pydantic
        # Interval already validated by Pydantic (1-12)
        pass

    def _validate_yearly(self, config: YearlyRecurrenceConfig) -> None:
        """Validate yearly recurrence configuration."""
        # Month, day, and time already validated by Pydantic
        # Additional validation: check if date is valid
        try:
            datetime(2024, config.month, config.day)
        except ValueError:
            raise ValueError(
                f"Invalid date: month={config.month}, day={config.day}"
            )

    def _validate_custom(self, config: CustomRecurrenceConfig) -> None:
        """Validate custom cron recurrence configuration."""
        # Validate cron expression
        try:
            # Test if cron expression is valid
            base_time = datetime.utcnow()
            cron = croniter(config.cron, base_time)
            # Try to get next execution time
            next_time = cron.get_next(datetime)
            logger.debug(f"Cron expression valid: next_time={next_time}")
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}")

    def extract_time(self, config_dict: Dict[str, Any]) -> Optional[time]:
        """
        Extract time from configuration.

        Args:
            config_dict: Configuration dictionary

        Returns:
            time: Extracted time or None
        """
        time_str = config_dict.get("time")
        if time_str:
            try:
                return time.fromisoformat(time_str)
            except ValueError:
                logger.error(f"Invalid time format: {time_str}")
                return None
        return None


# Singleton instance
_parser: Optional[RecurrenceParser] = None


def get_recurrence_parser() -> RecurrenceParser:
    """
    Get recurrence parser singleton instance.

    Returns:
        RecurrenceParser: Parser instance
    """
    global _parser

    if _parser is None:
        _parser = RecurrenceParser()

    return _parser
