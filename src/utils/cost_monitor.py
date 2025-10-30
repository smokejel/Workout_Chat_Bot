"""Cost monitoring module for tracking and limiting API expenses.

This module provides daily budget enforcement to prevent unexpected costs
from OpenAI API usage. It tracks costs per request and enforces a daily
spending limit.

Daily Budget: $5.00

Cost data is stored in data/cost_log.json with automatic daily reset.
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Tuple, Optional


# Configuration
COST_LOG_FILE = "data/cost_log.json"
DAILY_BUDGET = 5.00  # USD

# OpenAI API Pricing (as of January 2025)
# text-embedding-3-small: $0.00002 per 1K tokens
# gpt-4o-mini: $0.150 per 1M input tokens, $0.600 per 1M output tokens
PRICING = {
    "text-embedding-3-small": {
        "input": 0.00002 / 1000,  # per token
    },
    "gpt-4o-mini": {
        "input": 0.150 / 1_000_000,  # per token
        "output": 0.600 / 1_000_000,  # per token
    },
    "gpt-4o": {
        "input": 2.50 / 1_000_000,  # per token
        "output": 10.00 / 1_000_000,  # per token
    },
}


class CostMonitor:
    """Monitor and enforce daily budget limits for API usage."""

    def __init__(
        self,
        cost_log_file: str = COST_LOG_FILE,
        daily_budget: float = DAILY_BUDGET,
    ):
        """Initialize cost monitor.

        Args:
            cost_log_file: Path to JSON file storing cost data
            daily_budget: Maximum daily spending in USD
        """
        self.cost_log_file = Path(cost_log_file)
        self.daily_budget = daily_budget

        # Ensure data directory exists
        self.cost_log_file.parent.mkdir(parents=True, exist_ok=True)

        # Initialize file if it doesn't exist
        if not self.cost_log_file.exists():
            self._save_data({"date": datetime.now().date().isoformat(), "total_cost": 0.0, "requests": []})

    def _load_data(self) -> Dict:
        """Load cost data from file.

        Returns:
            Dictionary with date, total_cost, and requests list
        """
        try:
            with open(self.cost_log_file, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"date": datetime.now().date().isoformat(), "total_cost": 0.0, "requests": []}

    def _save_data(self, data: Dict) -> None:
        """Save cost data to file.

        Args:
            data: Dictionary with date, total_cost, and requests
        """
        with open(self.cost_log_file, "w") as f:
            json.dump(data, f, indent=2)

    def _reset_if_new_day(self, data: Dict) -> Dict:
        """Reset cost data if it's a new day.

        Args:
            data: Current cost data

        Returns:
            Cost data (reset if new day)
        """
        today = datetime.now().date().isoformat()

        if data.get("date") != today:
            # New day, reset costs
            return {
                "date": today,
                "total_cost": 0.0,
                "requests": [],
            }

        return data

    def calculate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int = 0,
    ) -> float:
        """Calculate cost for API usage.

        Args:
            model: Model name (e.g., "gpt-4o-mini", "text-embedding-3-small")
            input_tokens: Number of input tokens used
            output_tokens: Number of output tokens used (0 for embeddings)

        Returns:
            Cost in USD
        """
        if model not in PRICING:
            # Unknown model, assume gpt-4o-mini pricing as fallback
            model = "gpt-4o-mini"

        pricing = PRICING[model]
        cost = input_tokens * pricing["input"]

        if "output" in pricing:
            cost += output_tokens * pricing["output"]

        return cost

    def check_budget(self) -> Tuple[bool, str, float]:
        """Check if within daily budget.

        Returns:
            Tuple of (allowed: bool, message: str, remaining: float)
            - allowed: True if within budget, False if budget exceeded
            - message: Human-readable message
            - remaining: Remaining budget in USD
        """
        # Load and reset if new day
        data = self._load_data()
        data = self._reset_if_new_day(data)

        total_cost = data.get("total_cost", 0.0)
        remaining = self.daily_budget - total_cost

        if remaining <= 0:
            return (
                False,
                f"Daily budget of ${self.daily_budget:.2f} exceeded. "
                f"Total spent today: ${total_cost:.2f}. Try again tomorrow.",
                0.0,
            )

        return (
            True,
            f"Budget check passed. Remaining: ${remaining:.2f} / ${self.daily_budget:.2f}",
            remaining,
        )

    def record_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int = 0,
        metadata: Optional[Dict] = None,
    ) -> float:
        """Record API usage and update costs.

        Args:
            model: Model name
            input_tokens: Number of input tokens used
            output_tokens: Number of output tokens used
            metadata: Optional metadata to store with the request

        Returns:
            Cost of this request in USD
        """
        # Calculate cost
        cost = self.calculate_cost(model, input_tokens, output_tokens)

        # Load and reset if new day
        data = self._load_data()
        data = self._reset_if_new_day(data)

        # Add request record
        request_record = {
            "timestamp": datetime.now().isoformat(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": cost,
        }

        if metadata:
            request_record["metadata"] = metadata

        data["requests"].append(request_record)
        data["total_cost"] = data.get("total_cost", 0.0) + cost

        # Save updated data
        self._save_data(data)

        return cost

    def get_daily_stats(self) -> Dict:
        """Get statistics for today's usage.

        Returns:
            Dictionary with total_cost, request_count, remaining_budget, and breakdown
        """
        # Load and reset if new day
        data = self._load_data()
        data = self._reset_if_new_day(data)

        total_cost = data.get("total_cost", 0.0)
        requests = data.get("requests", [])

        # Calculate breakdown by model
        breakdown = {}
        for req in requests:
            model = req["model"]
            if model not in breakdown:
                breakdown[model] = {"count": 0, "cost": 0.0}
            breakdown[model]["count"] += 1
            breakdown[model]["cost"] += req["cost"]

        return {
            "date": data["date"],
            "total_cost": total_cost,
            "request_count": len(requests),
            "remaining_budget": max(0, self.daily_budget - total_cost),
            "daily_budget": self.daily_budget,
            "breakdown": breakdown,
        }

    def estimate_request_cost(self, estimated_tokens: int = 2000) -> float:
        """Estimate cost for a typical request.

        This is used to pre-check if a request is likely to fit within budget.

        Args:
            estimated_tokens: Estimated total tokens (default: 2000 for typical workout query)

        Returns:
            Estimated cost in USD
        """
        # Estimate breakdown:
        # - RAG retrieval: 2 documents * 500 tokens = 1000 tokens for embeddings
        # - LLM call: ~1500 input tokens (context + query), ~500 output tokens

        embedding_cost = self.calculate_cost("text-embedding-3-small", 1000, 0)
        llm_cost = self.calculate_cost("gpt-4o-mini", 1500, 500)

        return embedding_cost + llm_cost


# Convenience functions for direct usage
_default_monitor = None


def get_default_monitor() -> CostMonitor:
    """Get or create the default cost monitor instance."""
    global _default_monitor
    if _default_monitor is None:
        _default_monitor = CostMonitor()
    return _default_monitor


def check_budget() -> Tuple[bool, str, float]:
    """Check if within daily budget.

    Returns:
        Tuple of (allowed: bool, message: str, remaining: float)
    """
    monitor = get_default_monitor()
    return monitor.check_budget()


def record_usage(
    model: str,
    input_tokens: int,
    output_tokens: int = 0,
    metadata: Optional[Dict] = None,
) -> float:
    """Record API usage.

    Args:
        model: Model name
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        metadata: Optional metadata

    Returns:
        Cost in USD
    """
    monitor = get_default_monitor()
    return monitor.record_usage(model, input_tokens, output_tokens, metadata)


def get_daily_stats() -> Dict:
    """Get daily usage statistics.

    Returns:
        Dictionary with usage stats
    """
    monitor = get_default_monitor()
    return monitor.get_daily_stats()


def estimate_request_cost(estimated_tokens: int = 2000) -> float:
    """Estimate cost for a request.

    Args:
        estimated_tokens: Estimated token count

    Returns:
        Estimated cost in USD
    """
    monitor = get_default_monitor()
    return monitor.estimate_request_cost(estimated_tokens)
