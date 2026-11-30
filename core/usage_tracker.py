from dataclasses import dataclass, asdict
from threading import Lock


@dataclass
class UsageStatistics:

    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    total_latency_seconds: float = 0.0


class UsageTracker:

    def __init__(self):

        self._stats = UsageStatistics()
        self._lock = Lock()

    # ==========================================
    # RECORD SUCCESSFUL REQUEST
    # ==========================================

    def record_success(
        self,
        usage_metadata: dict | None,
        latency_seconds: float
    ):

        if latency_seconds < 0:

            raise ValueError(
                "Latency cannot be negative."
            )

        usage = usage_metadata or {}

        input_tokens = int(
            usage.get("input_tokens") or 0
        )

        output_tokens = int(
            usage.get("output_tokens") or 0
        )

        total_tokens = int(
            usage.get("total_tokens")
            or (input_tokens + output_tokens)
        )

        if min(
            input_tokens,
            output_tokens,
            total_tokens
        ) < 0:

            raise ValueError(
                "Token counts cannot be negative."
            )

        with self._lock:

            self._stats.total_requests += 1
            self._stats.successful_requests += 1

            self._stats.input_tokens += input_tokens
            self._stats.output_tokens += output_tokens
            self._stats.total_tokens += total_tokens

            self._stats.total_latency_seconds += (
                latency_seconds
            )

    # ==========================================
    # RECORD FAILED REQUEST
    # ==========================================

    def record_failure(
        self,
        latency_seconds: float = 0.0
    ):

        if latency_seconds < 0:

            raise ValueError(
                "Latency cannot be negative."
            )

        with self._lock:

            self._stats.total_requests += 1
            self._stats.failed_requests += 1

            self._stats.total_latency_seconds += (
                latency_seconds
            )

    # ==========================================
    # GET USAGE SUMMARY
    # ==========================================

    def get_summary(self) -> dict:

        with self._lock:

            summary = asdict(self._stats)

        total_requests = summary["total_requests"]

        successful_requests = summary[
            "successful_requests"
        ]

        summary["average_latency_seconds"] = round(
            summary["total_latency_seconds"]
            / total_requests,
            3
        ) if total_requests else 0.0

        summary["success_rate_percent"] = round(
            successful_requests
            / total_requests * 100,
            2
        ) if total_requests else 0.0

        summary["total_latency_seconds"] = round(
            summary["total_latency_seconds"],
            3
        )

        return summary

    # ==========================================
    # RESET STATISTICS
    # ==========================================

    def reset(self):

        with self._lock:

            self._stats = UsageStatistics()


# Shared usage tracker
usage_tracker = UsageTracker()