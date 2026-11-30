from unittest.mock import Mock, patch

import pytest

from core.retry_handler import RetryHandler

from core.exceptions import (
    LLMServiceUnavailableError,
    LLMTimeoutError,
    LLMAuthenticationError,
    LLMResponseError,
    RateLimitExceededError,
    PlanningError
)


def test_retry_handler():

    print("\n===== RETRY HANDLER TEST =====\n")

    handler = RetryHandler(
        max_retries=2,
        initial_delay=2,
        backoff_factor=2
    )

    # ==========================================
    # TEST 1: SUCCESS WITHOUT RETRY
    # ==========================================

    operation = Mock(
        return_value="SUCCESS"
    )

    result = handler.execute(operation)

    assert result == "SUCCESS"
    assert operation.call_count == 1

    print("Success Without Retry: PASS")

    # ==========================================
    # TEST 2: TEMPORARY FAILURE
    # ==========================================

    operation = Mock(
        side_effect=[
            LLMServiceUnavailableError(),
            "SUCCESS"
        ]
    )

    with patch(
        "core.retry_handler.sleep"
    ) as mock_sleep:

        result = handler.execute(operation)

        assert result == "SUCCESS"
        assert operation.call_count == 2

        mock_sleep.assert_called_once_with(2)

    print("Temporary Failure Recovery: PASS")

    # ==========================================
    # TEST 3: MULTIPLE RETRIES
    # ==========================================

    operation = Mock(
        side_effect=[
            LLMTimeoutError(),
            LLMServiceUnavailableError(),
            "SUCCESS"
        ]
    )

    with patch(
        "core.retry_handler.sleep"
    ) as mock_sleep:

        result = handler.execute(operation)

        assert result == "SUCCESS"
        assert operation.call_count == 3

        delays = [
            call.args[0]
            for call in mock_sleep.call_args_list
        ]

        assert delays == [2, 4]

    print("Multiple Retries: PASS")

    # ==========================================
    # TEST 4: ALL RETRIES EXHAUSTED
    # ==========================================

    operation = Mock(
        side_effect=LLMServiceUnavailableError()
    )

    with patch("core.retry_handler.sleep"):

        with pytest.raises(
            LLMServiceUnavailableError
        ):

            handler.execute(operation)

    assert operation.call_count == 3

    print("Retry Exhaustion: PASS")

    # ==========================================
    # TEST 5: AUTHENTICATION ERROR
    # ==========================================

    operation = Mock(
        side_effect=LLMAuthenticationError()
    )

    with patch(
        "core.retry_handler.sleep"
    ) as mock_sleep:

        with pytest.raises(
            LLMAuthenticationError
        ):

            handler.execute(operation)

        mock_sleep.assert_not_called()

    assert operation.call_count == 1

    print("Authentication Error Handling: PASS")

    # ==========================================
    # TEST 6: RATE LIMIT ERROR
    # ==========================================

    operation = Mock(
        side_effect=RateLimitExceededError()
    )

    with patch(
        "core.retry_handler.sleep"
    ) as mock_sleep:

        with pytest.raises(
            RateLimitExceededError
        ):

            handler.execute(operation)

        mock_sleep.assert_not_called()

    assert operation.call_count == 1

    print("Rate Limit Error Handling: PASS")

    # ==========================================
    # TEST 7: INVALID STRUCTURED RESPONSE
    # ==========================================

    operation = Mock(
        side_effect=[
            LLMResponseError(),
            "VALID RESPONSE"
        ]
    )

    with patch("core.retry_handler.sleep"):

        result = handler.execute(operation)

    assert result == "VALID RESPONSE"
    assert operation.call_count == 2

    print("Invalid Response Recovery: PASS")

    # ==========================================
    # TEST 8: NON-RETRYABLE ERRORS
    # ==========================================

    for error in [
        ValueError("Invalid input"),
        PlanningError(),
        RuntimeError("Unexpected error")
    ]:

        operation = Mock(
            side_effect=error
        )

        with patch(
            "core.retry_handler.sleep"
        ) as mock_sleep:

            with pytest.raises(type(error)):

                handler.execute(operation)

            mock_sleep.assert_not_called()

        assert operation.call_count == 1

    print("Non-Retryable Error Handling: PASS")

    # ==========================================
    # TEST 9: EXPONENTIAL BACKOFF
    # ==========================================

    assert handler.calculate_delay(0) == 2
    assert handler.calculate_delay(1) == 4
    assert handler.calculate_delay(2) == 8
    assert handler.calculate_delay(3) == 16
    assert handler.calculate_delay(4) == 30

    print("Exponential Backoff: PASS")

    # ==========================================
    # TEST 10: ARGUMENT FORWARDING
    # ==========================================

    operation = Mock(
        return_value="SUCCESS"
    )

    result = handler.execute(
        operation,
        prompt="Total orders",
        schema="QueryPlan"
    )

    assert result == "SUCCESS"

    operation.assert_called_once_with(
        prompt="Total orders",
        schema="QueryPlan"
    )

    print("Argument Forwarding: PASS")

    # ==========================================
    # TEST 11: INVALID CONFIGURATION
    # ==========================================

    with pytest.raises(ValueError):

        RetryHandler(max_retries=-1)

    with pytest.raises(ValueError):

        RetryHandler(initial_delay=0)

    with pytest.raises(ValueError):

        RetryHandler(backoff_factor=0.5)

    print("Configuration Validation: PASS")

    # ==========================================
    # TEST 12: ZERO RETRIES
    # ==========================================

    no_retry_handler = RetryHandler(
        max_retries=0
    )

    operation = Mock(
        side_effect=LLMTimeoutError()
    )

    with pytest.raises(LLMTimeoutError):

        no_retry_handler.execute(operation)

    assert operation.call_count == 1

    print("Zero Retry Configuration: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_retry_handler()