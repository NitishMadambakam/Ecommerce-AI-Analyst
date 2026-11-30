import logging

from time import sleep
from typing import Callable, TypeVar

from core.llm_config import get_llm_config

from core.exceptions import (
    EcommerceAIError,
    RateLimitExceededError
)


logger = logging.getLogger(__name__)

T = TypeVar("T")


class RetryHandler:

    def __init__(
        self,
        max_retries: int | None = None,
        initial_delay: float = 2.0,
        backoff_factor: float = 2.0,
        max_delay: float = 30.0
    ):

        if max_retries is None:

            max_retries = (
                get_llm_config().llm_max_retries
            )

        if max_retries < 0:

            raise ValueError(
                "Maximum retries cannot be negative."
            )

        if initial_delay <= 0:

            raise ValueError(
                "Initial delay must be positive."
            )

        if backoff_factor < 1:

            raise ValueError(
                "Backoff factor must be at least 1."
            )

        if max_delay < initial_delay:

            raise ValueError(
                "Maximum delay cannot be less "
                "than initial delay."
            )

        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay

    # ==========================================
    # DETERMINE WHETHER ERROR IS RETRYABLE
    # ==========================================

    def should_retry(
        self,
        error: Exception
    ) -> bool:

        if isinstance(
            error,
            RateLimitExceededError
        ):

            return False

        if not isinstance(
            error,
            EcommerceAIError
        ):

            return False

        return error.retryable

    # ==========================================
    # CALCULATE RETRY DELAY
    # ==========================================

    def calculate_delay(
        self,
        retry_index: int
    ) -> float:

        if retry_index < 0:

            raise ValueError(
                "Retry index cannot be negative."
            )

        delay = (
            self.initial_delay
            * self.backoff_factor ** retry_index
        )

        return min(
            delay,
            self.max_delay
        )

    # ==========================================
    # EXECUTE WITH RETRIES
    # ==========================================

    def execute(
        self,
        operation: Callable[..., T],
        *args,
        **kwargs
    ) -> T:

        total_attempts = (
            self.max_retries + 1
        )

        for attempt in range(total_attempts):

            try:

                return operation(
                    *args,
                    **kwargs
                )

            except Exception as error:

                # Permanent or unsupported error

                if not self.should_retry(error):

                    raise

                # No remaining attempts

                if attempt >= self.max_retries:

                    logger.error(
                        "Retry attempts exhausted | "
                        "Error: %s",
                        error.error_code
                    )

                    raise

                # Calculate exponential backoff

                delay = self.calculate_delay(
                    attempt
                )

                logger.warning(
                    "Temporary failure | "
                    "Error: %s | "
                    "Retry: %s/%s | "
                    "Waiting: %.2f seconds",
                    error.error_code,
                    attempt + 1,
                    self.max_retries,
                    delay
                )

                sleep(delay)


# Shared retry handler

retry_handler = RetryHandler()