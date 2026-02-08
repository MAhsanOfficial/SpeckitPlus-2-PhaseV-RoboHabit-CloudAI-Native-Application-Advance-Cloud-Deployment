"""
Date Parser for Chat API Service
Phase V Cloud-Native Todo Chatbot

This module provides natural language date parsing using dateparser library.
It converts human-readable date expressions to datetime objects.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple

import dateparser

from ..config import settings


logger = logging.getLogger(__name__)


class DateParser:
    """
    Natural language date parser.

    Converts expressions like "tomorrow", "next week", "in 3 days"
    to datetime objects.
    """

    def __init__(self):
        """Initialize date parser."""
        self.timezone = "UTC"

        # Dateparser settings
        self.dateparser_settings = {
            "TIMEZONE": self.timezone,
            "RETURN_AS_TIMEZONE_AWARE": True,
            "PREFER_DATES_FROM": "future",
            "RELATIVE_BASE": datetime.utcnow(),
        }

    def parse(self, text: str) -> Optional[Tuple[datetime, str]]:
        """
        Parse natural language date expression.

        Args:
            text: Date expression (e.g., "tomorrow", "next week")

        Returns:
            Tuple of (datetime, original_text) or None if parsing fails
        """
        try:
            # Try dateparser
            parsed_date = dateparser.parse(
                text,
                settings=self.dateparser_settings
            )

            if parsed_date:
                logger.debug(
                    f"Parsed date: '{text}' -> {parsed_date.isoformat()}"
                )
                return parsed_date, text

            # Try custom patterns
            parsed_date = self._parse_custom_patterns(text)
            if parsed_date:
                return parsed_date, text

            logger.debug(f"Could not parse date: '{text}'")
            return None

        except Exception as e:
            logger.error(f"Date parsing error: {str(e)}")
            return None

    def _parse_custom_patterns(self, text: str) -> Optional[datetime]:
        """
        Parse custom date patterns.

        Args:
            text: Date expression

        Returns:
            datetime or None
        """
        text_lower = text.lower().strip()

        # Today
        if text_lower in ["today", "tonight"]:
            return datetime.utcnow()

        # Tomorrow
        if text_lower == "tomorrow":
            return datetime.utcnow() + timedelta(days=1)

        # Day after tomorrow
        if text_lower in ["day after tomorrow", "overmorrow"]:
            return datetime.utcnow() + timedelta(days=2)

        # Next week
        if text_lower == "next week":
            return datetime.utcnow() + timedelta(weeks=1)

        # Next month
        if text_lower == "next month":
            return datetime.utcnow() + timedelta(days=30)

        # This weekend
        if text_lower in ["this weekend", "weekend"]:
            # Find next Saturday
            today = datetime.utcnow()
            days_until_saturday = (5 - today.weekday()) % 7
            if days_until_saturday == 0:
                days_until_saturday = 7
            return today + timedelta(days=days_until_saturday)

        # End of week
        if text_lower in ["end of week", "eow"]:
            # Find next Friday
            today = datetime.utcnow()
            days_until_friday = (4 - today.weekday()) % 7
            if days_until_friday == 0:
                days_until_friday = 7
            return today + timedelta(days=days_until_friday)

        # End of month
        if text_lower in ["end of month", "eom"]:
            today = datetime.utcnow()
            # Get last day of current month
            if today.month == 12:
                next_month = today.replace(year=today.year + 1, month=1, day=1)
            else:
                next_month = today.replace(month=today.month + 1, day=1)
            last_day = next_month - timedelta(days=1)
            return last_day

        return None

    def parse_relative_time(self, text: str) -> Optional[datetime]:
        """
        Parse relative time expressions.

        Args:
            text: Relative time expression (e.g., "in 3 hours", "in 2 days")

        Returns:
            datetime or None
        """
        import re

        # Pattern: "in X hours/days/weeks"
        pattern = r"in\s+(\d+)\s+(hour|hours|day|days|week|weeks|month|months)"
        match = re.search(pattern, text.lower())

        if match:
            amount = int(match.group(1))
            unit = match.group(2)

            if unit in ["hour", "hours"]:
                return datetime.utcnow() + timedelta(hours=amount)
            elif unit in ["day", "days"]:
                return datetime.utcnow() + timedelta(days=amount)
            elif unit in ["week", "weeks"]:
                return datetime.utcnow() + timedelta(weeks=amount)
            elif unit in ["month", "months"]:
                return datetime.utcnow() + timedelta(days=amount * 30)

        return None

    def extract_time(self, text: str) -> Optional[str]:
        """
        Extract time from text (e.g., "at 3pm", "at 15:00").

        Args:
            text: Text containing time

        Returns:
            Time string (HH:MM format) or None
        """
        import re

        # Pattern: "at 3pm", "at 15:00"
        patterns = [
            r"at\s+(\d{1,2}):(\d{2})",  # at 15:00
            r"at\s+(\d{1,2})\s*(am|pm)",  # at 3pm
        ]

        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                if len(match.groups()) == 2:
                    hour = int(match.group(1))
                    if match.group(2) == "pm" and hour < 12:
                        hour += 12
                    elif match.group(2) == "am" and hour == 12:
                        hour = 0
                    return f"{hour:02d}:00"
                else:
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    return f"{hour:02d}:{minute:02d}"

        return None

    def combine_date_time(
        self,
        date: datetime,
        time_str: Optional[str] = None
    ) -> datetime:
        """
        Combine date and time.

        Args:
            date: Date
            time_str: Time string (HH:MM format)

        Returns:
            Combined datetime
        """
        if time_str:
            try:
                hour, minute = map(int, time_str.split(":"))
                return date.replace(hour=hour, minute=minute, second=0, microsecond=0)
            except (ValueError, AttributeError):
                pass

        return date


# Singleton instance
_date_parser: Optional[DateParser] = None


def get_date_parser() -> DateParser:
    """
    Get date parser singleton instance.

    Returns:
        DateParser: Parser instance
    """
    global _date_parser

    if _date_parser is None:
        _date_parser = DateParser()

    return _date_parser
