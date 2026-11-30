import pytest

from core.exceptions import (
    EcommerceAIError,
    ConfigurationError,
    LLMError,
    LLMAuthenticationError,
    RateLimitExceededError,
    LLMTimeoutError,
    LLMResponseError,
    LLMServiceUnavailableError,
    PlanningError,
    SQLGenerationError,
    SQLValidationError,
    ExplanationError,
    DatabaseError,
    DatabaseConnectionError,
    QueryExecutionError,
    QueryTimeoutError,
    WorkflowError,
    MaximumRetriesExceededError
)

from core.rate_limiter import RateLimiter


def test_exceptions():

    print("\n===== CUSTOM EXCEPTIONS TEST =====\n")

    # ==========================================
    # TEST 1: EXCEPTION HIERARCHY
    # ==========================================

    exception_classes = [
        ConfigurationError,
        LLMError,
        LLMAuthenticationError,
        RateLimitExceededError,
        LLMTimeoutError,
        LLMResponseError,
        LLMServiceUnavailableError,
        PlanningError,
        SQLGenerationError,
        SQLValidationError,
        ExplanationError,
        DatabaseError,
        DatabaseConnectionError,
        QueryExecutionError,
        QueryTimeoutError,
        WorkflowError,
        MaximumRetriesExceededError
    ]

    for exception_class in exception_classes:

        assert issubclass(
            exception_class,
            EcommerceAIError
        )

    print("Exception Hierarchy: PASS")

    # ==========================================
    # TEST 2: DEFAULT MESSAGE
    # ==========================================

    error = LLMTimeoutError()

    assert str(error) == (
        "The AI service took too long to respond."
    )

    print("Default Error Message: PASS")

    # ==========================================
    # TEST 3: CUSTOM MESSAGE
    # ==========================================

    error = SQLValidationError(
        "Only SELECT queries are allowed."
    )

    assert str(error) == (
        "Only SELECT queries are allowed."
    )

    print("Custom Error Message: PASS")

    # ==========================================
    # TEST 4: ERROR CODES
    # ==========================================

    error_codes = [
        exception_class.error_code
        for exception_class in exception_classes
    ]

    assert len(error_codes) == len(set(error_codes))

    print("Unique Error Codes: PASS")

    # ==========================================
    # TEST 5: HTTP STATUS CODES
    # ==========================================

    assert RateLimitExceededError.status_code == 429
    assert LLMTimeoutError.status_code == 504
    assert SQLValidationError.status_code == 422
    assert DatabaseConnectionError.status_code == 503

    print("HTTP Status Codes: PASS")

    # ==========================================
    # TEST 6: RETRYABLE ERRORS
    # ==========================================

    assert LLMTimeoutError.retryable is True
    assert RateLimitExceededError.retryable is True
    assert LLMServiceUnavailableError.retryable is True

    assert LLMAuthenticationError.retryable is False
    assert SQLValidationError.retryable is False
    assert ConfigurationError.retryable is False

    print("Retry Classification: PASS")

    # ==========================================
    # TEST 7: ERROR SERIALIZATION
    # ==========================================

    error = LLMTimeoutError()

    result = error.to_dict()

    assert result["error_code"] == "LLM_TIMEOUT"
    assert result["retryable"] is True
    assert "message" in result

    print("Error Serialization: PASS")

    # ==========================================
    # TEST 8: BASE EXCEPTION HANDLING
    # ==========================================

    with pytest.raises(EcommerceAIError):

        raise SQLValidationError()

    with pytest.raises(LLMError):

        raise LLMTimeoutError()

    with pytest.raises(DatabaseError):

        raise QueryExecutionError()

    print("Base Exception Handling: PASS")

    # ==========================================
    # TEST 9: RATE LIMITER INTEGRATION
    # ==========================================

    limiter = RateLimiter(
        rpm=1,
        tpm=1000,
        rpd=10
    )

    limiter.acquire(100)

    with pytest.raises(
        RateLimitExceededError
    ) as error:

        limiter.acquire(100)

    assert error.value.status_code == 429

    assert error.value.retryable is True

    assert (
        error.value.error_code
        == "RATE_LIMIT_EXCEEDED"
    )

    print("Rate Limiter Integration: PASS")

    # ==========================================
    # DISPLAY SAMPLE ERROR
    # ==========================================

    print("\n===== SAMPLE ERROR RESPONSE =====\n")

    print(error.value.to_dict())

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_exceptions()