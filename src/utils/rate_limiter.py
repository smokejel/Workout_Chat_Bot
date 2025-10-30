"""Rate limiting module for controlling API usage per user.

This module provides browser fingerprint-based rate limiting to prevent abuse
and manage API costs. Rate limits are enforced per unique browser session.

Rate Limits:
    - 5 requests per hour
    - 20 requests per day

Rate limit data is stored in data/rate_limits.json with automatic cleanup
of entries older than 24 hours.
"""

import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Tuple, Dict, List


# Configuration
RATE_LIMITS_FILE = "data/rate_limits.json"
HOURLY_LIMIT = 5
DAILY_LIMIT = 20
CLEANUP_THRESHOLD_HOURS = 24


class RateLimiter:
    """Rate limiter using browser fingerprints to track usage."""

    def __init__(
        self,
        rate_limits_file: str = RATE_LIMITS_FILE,
        hourly_limit: int = HOURLY_LIMIT,
        daily_limit: int = DAILY_LIMIT,
    ):
        """Initialize rate limiter.

        Args:
            rate_limits_file: Path to JSON file storing rate limit data
            hourly_limit: Maximum requests allowed per hour
            daily_limit: Maximum requests allowed per day
        """
        self.rate_limits_file = Path(rate_limits_file)
        self.hourly_limit = hourly_limit
        self.daily_limit = daily_limit

        # Ensure data directory exists
        self.rate_limits_file.parent.mkdir(parents=True, exist_ok=True)

        # Initialize file if it doesn't exist
        if not self.rate_limits_file.exists():
            self._save_data({})

    def get_fingerprint(self, session_info: Dict[str, str]) -> str:
        """Generate SHA256 fingerprint from session information.

        Args:
            session_info: Dictionary containing session data (e.g., user_agent, ip)

        Returns:
            SHA256 hash of session information
        """
        # Sort keys to ensure consistent hashing
        sorted_info = sorted(session_info.items())
        fingerprint_string = "|".join(f"{k}:{v}" for k, v in sorted_info)

        # Generate SHA256 hash
        hash_object = hashlib.sha256(fingerprint_string.encode())
        return hash_object.hexdigest()

    def _load_data(self) -> Dict[str, List[str]]:
        """Load rate limit data from file.

        Returns:
            Dictionary mapping fingerprints to lists of ISO timestamp strings
        """
        try:
            with open(self.rate_limits_file, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save_data(self, data: Dict[str, List[str]]) -> None:
        """Save rate limit data to file.

        Args:
            data: Dictionary mapping fingerprints to lists of ISO timestamp strings
        """
        with open(self.rate_limits_file, "w") as f:
            json.dump(data, f, indent=2)

    def _cleanup_old_entries(self, data: Dict[str, List[str]]) -> Dict[str, List[str]]:
        """Remove entries older than cleanup threshold.

        Args:
            data: Current rate limit data

        Returns:
            Cleaned data with old entries removed
        """
        cutoff_time = datetime.now() - timedelta(hours=CLEANUP_THRESHOLD_HOURS)
        cleaned_data = {}

        for fingerprint, timestamps in data.items():
            # Filter timestamps newer than cutoff
            recent_timestamps = [
                ts
                for ts in timestamps
                if datetime.fromisoformat(ts) > cutoff_time
            ]

            # Only keep fingerprint if it has recent timestamps
            if recent_timestamps:
                cleaned_data[fingerprint] = recent_timestamps

        return cleaned_data

    def check_rate_limit(self, fingerprint: str) -> Tuple[bool, str]:
        """Check if user is within rate limits.

        Args:
            fingerprint: User's browser fingerprint hash

        Returns:
            Tuple of (allowed: bool, message: str)
            - allowed: True if request is allowed, False if rate limit exceeded
            - message: Human-readable message explaining the result
        """
        # Load and clean data
        data = self._load_data()
        data = self._cleanup_old_entries(data)

        # Get user's request history
        timestamps = data.get(fingerprint, [])

        # Convert to datetime objects
        request_times = [datetime.fromisoformat(ts) for ts in timestamps]

        # Calculate time windows
        now = datetime.now()
        one_hour_ago = now - timedelta(hours=1)
        one_day_ago = now - timedelta(days=1)

        # Count requests in each window
        hourly_requests = sum(1 for t in request_times if t > one_hour_ago)
        daily_requests = sum(1 for t in request_times if t > one_day_ago)

        # Check hourly limit
        if hourly_requests >= self.hourly_limit:
            time_until_reset = one_hour_ago + timedelta(hours=1)
            minutes_left = int((time_until_reset - now).total_seconds() / 60)
            return (
                False,
                f"Hourly limit exceeded ({self.hourly_limit} requests/hour). "
                f"Try again in {minutes_left} minutes.",
            )

        # Check daily limit
        if daily_requests >= self.daily_limit:
            time_until_reset = one_day_ago + timedelta(days=1)
            hours_left = int((time_until_reset - now).total_seconds() / 3600)
            return (
                False,
                f"Daily limit exceeded ({self.daily_limit} requests/day). "
                f"Try again in {hours_left} hours.",
            )

        # Within limits
        return (
            True,
            f"Request allowed ({hourly_requests + 1}/{self.hourly_limit} hourly, "
            f"{daily_requests + 1}/{self.daily_limit} daily)",
        )

    def record_request(self, fingerprint: str) -> None:
        """Record a new request for the given fingerprint.

        Args:
            fingerprint: User's browser fingerprint hash
        """
        # Load and clean data
        data = self._load_data()
        data = self._cleanup_old_entries(data)

        # Add new timestamp
        if fingerprint not in data:
            data[fingerprint] = []

        data[fingerprint].append(datetime.now().isoformat())

        # Save updated data
        self._save_data(data)

    def get_usage_stats(self, fingerprint: str) -> Dict[str, int]:
        """Get current usage statistics for a fingerprint.

        Args:
            fingerprint: User's browser fingerprint hash

        Returns:
            Dictionary with hourly_count, daily_count, hourly_remaining, daily_remaining
        """
        # Load and clean data
        data = self._load_data()
        data = self._cleanup_old_entries(data)

        # Get user's request history
        timestamps = data.get(fingerprint, [])
        request_times = [datetime.fromisoformat(ts) for ts in timestamps]

        # Calculate time windows
        now = datetime.now()
        one_hour_ago = now - timedelta(hours=1)
        one_day_ago = now - timedelta(days=1)

        # Count requests
        hourly_count = sum(1 for t in request_times if t > one_hour_ago)
        daily_count = sum(1 for t in request_times if t > one_day_ago)

        return {
            "hourly_count": hourly_count,
            "daily_count": daily_count,
            "hourly_remaining": max(0, self.hourly_limit - hourly_count),
            "daily_remaining": max(0, self.daily_limit - daily_count),
            "hourly_limit": self.hourly_limit,
            "daily_limit": self.daily_limit,
        }


# Convenience functions for direct usage
_default_limiter = None


def get_default_limiter() -> RateLimiter:
    """Get or create the default rate limiter instance."""
    global _default_limiter
    if _default_limiter is None:
        _default_limiter = RateLimiter()
    return _default_limiter


def check_rate_limit(session_info: Dict[str, str]) -> Tuple[bool, str, str]:
    """Check rate limit for a session.

    Args:
        session_info: Dictionary containing session data

    Returns:
        Tuple of (allowed: bool, message: str, fingerprint: str)
    """
    limiter = get_default_limiter()
    fingerprint = limiter.get_fingerprint(session_info)
    allowed, message = limiter.check_rate_limit(fingerprint)
    return allowed, message, fingerprint


def record_request(fingerprint: str) -> None:
    """Record a request for the given fingerprint.

    Args:
        fingerprint: User's browser fingerprint hash
    """
    limiter = get_default_limiter()
    limiter.record_request(fingerprint)


def get_usage_stats(session_info: Dict[str, str]) -> Dict[str, int]:
    """Get usage statistics for a session.

    Args:
        session_info: Dictionary containing session data

    Returns:
        Dictionary with usage statistics
    """
    limiter = get_default_limiter()
    fingerprint = limiter.get_fingerprint(session_info)
    return limiter.get_usage_stats(fingerprint)
