from collections import deque
from datetime import datetime
from threading import Lock
from time import monotonic
from zoneinfo import ZoneInfo

from core.llm_config import get_llm_config

from core.exceptions import RateLimitExceededError


class RateLimiter:

    def __init__(
        self,
        rpm: int,
        tpm: int,
        rpd: int
    ):

        if min(rpm, tpm, rpd) <= 0:

            raise ValueError(
                "Rate limits must be positive."
            )

        self.rpm = rpm
        self.tpm = tpm
        self.rpd = rpd

        self._requests = deque()
        self._tokens = deque()

        self._daily_requests = 0
        self._current_day = self._get_current_day()

        self._lock = Lock()

    # ==========================================
    # GET CURRENT QUOTA DAY
    # ==========================================

    def _get_current_day(self):

        return datetime.now(
            ZoneInfo("America/Los_Angeles")
        ).date()

    # ==========================================
    # REMOVE EXPIRED RECORDS
    # ==========================================

    def _cleanup(self, now):

        cutoff = now - 60

        while (
            self._requests
            and self._requests[0] <= cutoff
        ):

            self._requests.popleft()

        while (
            self._tokens
            and self._tokens[0][0] <= cutoff
        ):

            self._tokens.popleft()

        current_day = self._get_current_day()

        if current_day != self._current_day:

            self._daily_requests = 0
            self._current_day = current_day

    # ==========================================
    # CHECK AND RESERVE REQUEST
    # ==========================================

    def acquire(self, estimated_tokens: int = 0):

        if estimated_tokens < 0:

            raise ValueError(
                "Estimated tokens cannot be negative."
            )

        with self._lock:

            now = monotonic()

            self._cleanup(now)

            current_rpm = len(self._requests)

            current_tpm = sum(
                tokens
                for _, tokens in self._tokens
            )

            # Check daily request limit

            if self._daily_requests >= self.rpd:

                raise RateLimitExceededError(
                    "Daily request limit exceeded."
                )

            # Check requests per minute

            if current_rpm >= self.rpm:

                raise RateLimitExceededError(
                    "Requests per minute limit exceeded."
                )

            # Check tokens per minute

            if (
                current_tpm + estimated_tokens
                > self.tpm
            ):

                raise RateLimitExceededError(
                    "Tokens per minute limit exceeded."
                )

            # Reserve usage before making API request

            self._requests.append(now)

            self._tokens.append(
                (now, estimated_tokens)
            )

            self._daily_requests += 1

    # ==========================================
    # GET RATE LIMIT SUMMARY
    # ==========================================

    def get_summary(self) -> dict:

        with self._lock:

            now = monotonic()

            self._cleanup(now)

            current_rpm = len(self._requests)

            current_tpm = sum(
                tokens
                for _, tokens in self._tokens
            )

            return {
                "rpm_limit": self.rpm,
                "rpm_used": current_rpm,
                "rpm_remaining": (
                    self.rpm - current_rpm
                ),

                "tpm_limit": self.tpm,
                "tpm_used": current_tpm,
                "tpm_remaining": (
                    self.tpm - current_tpm
                ),

                "rpd_limit": self.rpd,
                "rpd_used": self._daily_requests,
                "rpd_remaining": (
                    self.rpd - self._daily_requests
                )
            }


# ==========================================
# SHARED RATE LIMITER
# ==========================================

config = get_llm_config()

rate_limiter = RateLimiter(
    rpm=config.llm_rpm,
    tpm=config.llm_tpm,
    rpd=config.llm_rpd
)