"""
Execution Time Calculator for Recurring Task Service
Phase V Cloud-Native Todo Chatbot

This module calculates the next execution time for recurring tasks
based on recurrence patterns and configurations.
"""

import logging
from datetime import datetime, timedelta, time
from typing import Optional, Dict, Any

from croniter import croniter

from ..models.recurrence_config import parse_recurrence_config


logger = logging.getLogger(__name__)


class ExecutionCalculator:
    """
    Execution time calculator for recurring tasks.

    This class calculates the next execution time based on recurrence
    patterns and configurations.
    """

    def __init__(self):
        """Initialize execution calculator."""
        self.weekday_map = {
            "monday": 0,
            "tuesday": 1,
            "wednesday": 2,
            "thursday": 3,
            "friday": 4,
            "saturday": 5,
            "sunday": 6,
        }

    def calculate_next_execution(
        self,
        pattern: str,
        config: Dict[str, Any],
        current_time: Optional[datetime] = None
    ) -> datetime:
        """
        Calculate next execution time.

        Args:
            pattern: Recurrence pattern
            config: Configuration dictionary
            current_time: Current time (defaults to now)

        Returns:
            datetime: Next execution time

        Raises:
            ValueError: If calculation fails
        """
        if current_time is None:
            current_time = datetime.utcnow()

        try:
            # Parse configuration
            parsed_config = parse_recurrence_config(pattern, config)

            # Calculate based on pattern
            if pattern == "daily":
                return self._calculate_daily(parsed_config, current_time)
            elif pattern == "weekly":
                return self._calculate_weekly(parsed_config, current_time)
            elif pattern == "monthly":
                return self._calculate_monthly(parsed_config, current_time)
            elif pattern == "yearly":
                return self._calculate_yearly(parsed_config, current_time)
            elif pattern == "custom":
                return self._calculate_custom(parsed_config, current_time)
            else:
                raise ValueError(f"Unknown pattern: {pattern}")

        except Exception as e:
            logger.error(f"Error calculating next execution: {str(e)}")
            raise ValueError(f"Failed to calculate next execution: {str(e)}")

    def _calculate_daily(self, config, current_time: datetime) -> datetime:
        """Calculate next execution for daily recurrence."""
        # Parse time
        exec_time = time.fromisoformat(config.time)

        # Start with today at the specified time
        next_time = current_time.replace(
            hour=exec_time.hour,
            minute=exec_time.minute,
            second=0,
            microsecond=0
        )

        # If time has passed today, move to next interval
        if next_time <= current_time:
            next_time += timedelta(days=config.interval)

        return next_time

    def _calculate_weekly(self, config, current_time: datetime) -> datetime:
        """Calculate next execution for weekly recurrence."""
        # Parse time
        exec_time = time.fromisoformat(config.time)

        # Get target weekdays
        target_weekdays = [self.weekday_map[day] for day in config.days]
        target_weekdays.sort()

        # Find next occurrence
        current_weekday = current_time.weekday()
        days_ahead = None

        # Check if any target day is later this week
        for target_day in target_weekdays:
            if target_day > current_weekday:
                days_ahead = target_day - current_weekday
                break
            elif target_day == current_weekday:
                # Check if time hasn't passed yet today
                today_at_time = current_time.replace(
                    hour=exec_time.hour,
                    minute=exec_time.minute,
                    second=0,
                    microsecond=0
                )
                if today_at_time > current_time:
                    days_ahead = 0
                    break

        # If no day found this week, use first day of next interval
        if days_ahead is None:
            days_ahead = (7 - current_weekday) + target_weekdays[0]
            # Add additional weeks if interval > 1
            if config.interval > 1:
                days_ahead += (config.interval - 1) * 7

        next_time = current_time + timedelta(days=days_ahead)
        next_time = next_time.replace(
            hour=exec_time.hour,
            minute=exec_time.minute,
            second=0,
            microsecond=0
        )

        return next_time

    def _calculate_monthly(self, config, current_time: datetime) -> datetime:
        """Calculate next execution for monthly recurrence."""
        # Parse time
        exec_time = time.fromisoformat(config.time)

        # Get target days
        target_days = sorted(config.days)

        # Find next occurrence
        current_day = current_time.day
        next_day = None

        # Check if any target day is later this month
        for target_day in target_days:
            if target_day > current_day:
                # Check if day exists in current month
                try:
                    next_time = current_time.replace(
                        day=target_day,
                        hour=exec_time.hour,
                        minute=exec_time.minute,
                        second=0,
                        microsecond=0
                    )
                    return next_time
                except ValueError:
                    # Day doesn't exist in this month (e.g., Feb 31)
                    continue
            elif target_day == current_day:
                # Check if time hasn't passed yet today
                today_at_time = current_time.replace(
                    hour=exec_time.hour,
                    minute=exec_time.minute,
                    second=0,
                    microsecond=0
                )
                if today_at_time > current_time:
                    return today_at_time

        # No day found this month, move to next interval
        next_month = current_time.month + config.interval
        next_year = current_time.year

        while next_month > 12:
            next_month -= 12
            next_year += 1

        # Try first target day in next month
        for target_day in target_days:
            try:
                next_time = datetime(
                    next_year,
                    next_month,
                    target_day,
                    exec_time.hour,
                    exec_time.minute,
                    0,
                    0
                )
                return next_time
            except ValueError:
                # Day doesn't exist in this month
                continue

        # Fallback: first day of next month
        return datetime(
            next_year,
            next_month,
            1,
            exec_time.hour,
            exec_time.minute,
            0,
            0
        )

    def _calculate_yearly(self, config, current_time: datetime) -> datetime:
        """Calculate next execution for yearly recurrence."""
        # Parse time
        exec_time = time.fromisoformat(config.time)

        # Try this year first
        try:
            next_time = datetime(
                current_time.year,
                config.month,
                config.day,
                exec_time.hour,
                exec_time.minute,
                0,
                0
            )

            if next_time > current_time:
                return next_time
        except ValueError:
            # Date doesn't exist this year (e.g., Feb 29 in non-leap year)
            pass

        # Try next year
        try:
            next_time = datetime(
                current_time.year + 1,
                config.month,
                config.day,
                exec_time.hour,
                exec_time.minute,
                0,
                0
            )
            return next_time
        except ValueError:
            # Date doesn't exist next year either
            # Fallback: first day of target month next year
            return datetime(
                current_time.year + 1,
                config.month,
                1,
                exec_time.hour,
                exec_time.minute,
                0,
                0
            )

    def _calculate_custom(self, config, current_time: datetime) -> datetime:
        """Calculate next execution for custom cron recurrence."""
        try:
            cron = croniter(config.cron, current_time)
            next_time = cron.get_next(datetime)
            return next_time
        except Exception as e:
            logger.error(f"Error calculating cron next time: {str(e)}")
            raise ValueError(f"Failed to calculate cron next time: {str(e)}")


# Singleton instance
_calculator: Optional[ExecutionCalculator] = None


def get_execution_calculator() -> ExecutionCalculator:
    """
    Get execution calculator singleton instance.

    Returns:
        ExecutionCalculator: Calculator instance
    """
    global _calculator

    if _calculator is None:
        _calculator = ExecutionCalculator()

    return _calculator
