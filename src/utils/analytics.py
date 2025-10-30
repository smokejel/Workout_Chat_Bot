"""Analytics module for tracking usage events.

This module provides JSONL (JSON Lines) event logging for tracking user
interactions, errors, and system events. Each event is appended as a single
JSON object on a new line for easy parsing and analysis.

Tracked Events:
    - workout_generated: Successful workout recommendation
    - rate_limit_hit: User exceeded rate limit
    - budget_exceeded: Daily budget limit reached
    - error: System error occurred
    - session_start: New user session started
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List


# Configuration
ANALYTICS_FILE = "data/analytics.jsonl"


class Analytics:
    """Analytics tracker using JSONL format."""

    def __init__(self, analytics_file: str = ANALYTICS_FILE):
        """Initialize analytics tracker.

        Args:
            analytics_file: Path to JSONL file for storing events
        """
        self.analytics_file = Path(analytics_file)

        # Ensure data directory exists
        self.analytics_file.parent.mkdir(parents=True, exist_ok=True)

        # Create file if it doesn't exist
        if not self.analytics_file.exists():
            self.analytics_file.touch()

    def log_event(
        self,
        event_type: str,
        data: Optional[Dict] = None,
        fingerprint: Optional[str] = None,
    ) -> None:
        """Log an analytics event.

        Args:
            event_type: Type of event (e.g., "workout_generated", "error")
            data: Optional dictionary with event-specific data
            fingerprint: Optional user fingerprint hash
        """
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
        }

        if fingerprint:
            event["fingerprint"] = fingerprint

        if data:
            event["data"] = data

        # Append to JSONL file
        with open(self.analytics_file, "a") as f:
            f.write(json.dumps(event) + "\n")

    def log_workout_generated(
        self,
        fingerprint: str,
        muscle_group: str,
        style: str,
        time_available: int,
        workout_style: str,
    ) -> None:
        """Log a successful workout generation.

        Args:
            fingerprint: User fingerprint hash
            muscle_group: Target muscle group
            style: Workout style category
            time_available: Time in minutes
            workout_style: Full workout style name
        """
        self.log_event(
            "workout_generated",
            data={
                "muscle_group": muscle_group,
                "style": style,
                "time_available": time_available,
                "workout_style": workout_style,
            },
            fingerprint=fingerprint,
        )

    def log_rate_limit_hit(self, fingerprint: str, limit_type: str) -> None:
        """Log a rate limit violation.

        Args:
            fingerprint: User fingerprint hash
            limit_type: Type of limit hit ("hourly" or "daily")
        """
        self.log_event(
            "rate_limit_hit",
            data={"limit_type": limit_type},
            fingerprint=fingerprint,
        )

    def log_budget_exceeded(self, total_cost: float, daily_budget: float) -> None:
        """Log a budget limit violation.

        Args:
            total_cost: Total cost spent today
            daily_budget: Daily budget limit
        """
        self.log_event(
            "budget_exceeded",
            data={
                "total_cost": total_cost,
                "daily_budget": daily_budget,
            },
        )

    def log_error(
        self,
        error_type: str,
        error_message: str,
        fingerprint: Optional[str] = None,
    ) -> None:
        """Log an error event.

        Args:
            error_type: Type of error (e.g., "llm_error", "rag_error")
            error_message: Error message or description
            fingerprint: Optional user fingerprint hash
        """
        self.log_event(
            "error",
            data={
                "error_type": error_type,
                "error_message": error_message,
            },
            fingerprint=fingerprint,
        )

    def log_session_start(self, fingerprint: str) -> None:
        """Log a new session start.

        Args:
            fingerprint: User fingerprint hash
        """
        self.log_event("session_start", fingerprint=fingerprint)

    def log_no_match(
        self,
        fingerprint: str,
        muscle_group: str,
        style: str,
        time_available: int,
    ) -> None:
        """Log when no workouts match the user's criteria.

        Args:
            fingerprint: User fingerprint hash
            muscle_group: Target muscle group
            style: Workout style category
            time_available: Time in minutes
        """
        self.log_event(
            "no_match",
            data={
                "muscle_group": muscle_group,
                "style": style,
                "time_available": time_available,
            },
            fingerprint=fingerprint,
        )

    def read_events(
        self,
        event_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[Dict]:
        """Read events from the analytics file with optional filtering.

        Args:
            event_type: Filter by event type (None = all events)
            start_date: Filter events after this date (inclusive)
            end_date: Filter events before this date (inclusive)

        Returns:
            List of event dictionaries
        """
        if not self.analytics_file.exists():
            return []

        events = []

        with open(self.analytics_file, "r") as f:
            for line in f:
                try:
                    event = json.loads(line.strip())

                    # Filter by event type
                    if event_type and event.get("event_type") != event_type:
                        continue

                    # Filter by date range
                    event_time = datetime.fromisoformat(event["timestamp"])

                    if start_date and event_time < start_date:
                        continue

                    if end_date and event_time > end_date:
                        continue

                    events.append(event)

                except json.JSONDecodeError:
                    # Skip malformed lines
                    continue

        return events

    def get_summary_stats(self, days: int = 7) -> Dict:
        """Get summary statistics for the last N days.

        Args:
            days: Number of days to include (default: 7)

        Returns:
            Dictionary with summary statistics
        """
        start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        start_date = start_date.replace(day=start_date.day - days + 1)

        events = self.read_events(start_date=start_date)

        # Count events by type
        event_counts = {}
        for event in events:
            event_type = event.get("event_type", "unknown")
            event_counts[event_type] = event_counts.get(event_type, 0) + 1

        # Count unique users (fingerprints)
        unique_users = len(set(e.get("fingerprint") for e in events if e.get("fingerprint")))

        # Analyze workout generations
        workouts = [e for e in events if e.get("event_type") == "workout_generated"]
        muscle_groups = {}
        styles = {}

        for workout in workouts:
            data = workout.get("data", {})
            mg = data.get("muscle_group", "unknown")
            st = data.get("style", "unknown")

            muscle_groups[mg] = muscle_groups.get(mg, 0) + 1
            styles[st] = styles.get(st, 0) + 1

        return {
            "period_days": days,
            "total_events": len(events),
            "unique_users": unique_users,
            "event_counts": event_counts,
            "top_muscle_groups": sorted(muscle_groups.items(), key=lambda x: x[1], reverse=True)[:5],
            "top_styles": sorted(styles.items(), key=lambda x: x[1], reverse=True)[:5],
        }


# Convenience functions for direct usage
_default_analytics = None


def get_default_analytics() -> Analytics:
    """Get or create the default analytics instance."""
    global _default_analytics
    if _default_analytics is None:
        _default_analytics = Analytics()
    return _default_analytics


def log_event(
    event_type: str,
    data: Optional[Dict] = None,
    fingerprint: Optional[str] = None,
) -> None:
    """Log an analytics event.

    Args:
        event_type: Type of event
        data: Optional event data
        fingerprint: Optional user fingerprint
    """
    analytics = get_default_analytics()
    analytics.log_event(event_type, data, fingerprint)


def log_workout_generated(
    fingerprint: str,
    muscle_group: str,
    style: str,
    time_available: int,
    workout_style: str,
) -> None:
    """Log a successful workout generation.

    Args:
        fingerprint: User fingerprint hash
        muscle_group: Target muscle group
        style: Workout style category
        time_available: Time in minutes
        workout_style: Full workout style name
    """
    analytics = get_default_analytics()
    analytics.log_workout_generated(
        fingerprint, muscle_group, style, time_available, workout_style
    )


def log_rate_limit_hit(fingerprint: str, limit_type: str) -> None:
    """Log a rate limit violation.

    Args:
        fingerprint: User fingerprint hash
        limit_type: Type of limit ("hourly" or "daily")
    """
    analytics = get_default_analytics()
    analytics.log_rate_limit_hit(fingerprint, limit_type)


def log_budget_exceeded(total_cost: float, daily_budget: float) -> None:
    """Log a budget limit violation.

    Args:
        total_cost: Total cost spent today
        daily_budget: Daily budget limit
    """
    analytics = get_default_analytics()
    analytics.log_budget_exceeded(total_cost, daily_budget)


def log_error(
    error_type: str,
    error_message: str,
    fingerprint: Optional[str] = None,
) -> None:
    """Log an error event.

    Args:
        error_type: Type of error
        error_message: Error message
        fingerprint: Optional user fingerprint
    """
    analytics = get_default_analytics()
    analytics.log_error(error_type, error_message, fingerprint)


def log_session_start(fingerprint: str) -> None:
    """Log a new session start.

    Args:
        fingerprint: User fingerprint hash
    """
    analytics = get_default_analytics()
    analytics.log_session_start(fingerprint)


def log_no_match(
    fingerprint: str,
    muscle_group: str,
    style: str,
    time_available: int,
) -> None:
    """Log when no workouts match criteria.

    Args:
        fingerprint: User fingerprint hash
        muscle_group: Target muscle group
        style: Workout style category
        time_available: Time in minutes
    """
    analytics = get_default_analytics()
    analytics.log_no_match(fingerprint, muscle_group, style, time_available)


def get_summary_stats(days: int = 7) -> Dict:
    """Get summary statistics for the last N days.

    Args:
        days: Number of days to include

    Returns:
        Dictionary with summary statistics
    """
    analytics = get_default_analytics()
    return analytics.get_summary_stats(days)
