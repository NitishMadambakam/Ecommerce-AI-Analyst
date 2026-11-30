from unittest.mock import patch, MagicMock

import pytest

from pydantic import BaseModel
from langchain_core.messages import AIMessage

from core.llm_service import LLMService

from core.usage_tracker import UsageTracker

from core.rate_limiter import RateLimiter

from core.exceptions import (
    LLMTimeoutError,
    LLMResponseError,
    RateLimitExceededError
)


class SampleResponse(BaseModel):

    metric: str
    value: int


def test_llm_service():

    print("\n===== LLM SERVICE TEST =====\n")

    service = LLMService()

    tracker = UsageTracker()

    limiter = RateLimiter(
        rpm=10,
        tpm=100000,
        rpd=100
    )

    with (
        patch(
            "core.llm_service.usage_tracker",
            tracker
        ),
        patch(
            "core.llm_service.rate_limiter",
            limiter
        )
    ):

        # ======================================
        # TEST 1: TOKEN ESTIMATION
        # ======================================

        tokens = service.estimate_tokens(
            "Total orders"
        )

        assert tokens > 0

        structured_tokens = service.estimate_tokens(
            "Total orders",
            SampleResponse
        )

        assert structured_tokens > tokens

        print("Token Estimation: PASS")

        # ======================================
        # TEST 2: INVALID PROMPT
        # ======================================

        with pytest.raises(ValueError):

            service.invoke("")

        with pytest.raises(ValueError):

            service.invoke("   ")

        print("Prompt Validation: PASS")

        # ======================================
        # TEST 3: NORMAL TEXT RESPONSE
        # ======================================

        mock_llm = MagicMock()

        mock_llm.invoke.return_value = AIMessage(
            content="Connection successful",
            usage_metadata={
                "input_tokens": 10,
                "output_tokens": 5,
                "total_tokens": 15
            }
        )

        with patch(
            "core.llm_service.get_llm",
            return_value=mock_llm
        ):

            result = service.invoke(
                "Test connection"
            )

        assert result == "Connection successful"

        print("Text Invocation: PASS")

        # ======================================
        # TEST 4: CONTENT BLOCK RESPONSE
        # ======================================

        mock_llm.invoke.return_value = AIMessage(
            content=[
                {
                    "type": "text",
                    "text": "Block response"
                }
            ],
            usage_metadata={
                "input_tokens": 10,
                "output_tokens": 5,
                "total_tokens": 15
            }
        )

        with patch(
            "core.llm_service.get_llm",
            return_value=mock_llm
        ):

            result = service.invoke(
                "Test content blocks"
            )

        assert result == "Block response"

        print("Content Block Handling: PASS")

        # ======================================
        # TEST 5: STRUCTURED RESPONSE
        # ======================================

        mock_structured_llm = MagicMock()

        mock_structured_llm.invoke.return_value = {
            "raw": AIMessage(
                content="",
                usage_metadata={
                    "input_tokens": 20,
                    "output_tokens": 10,
                    "total_tokens": 30
                }
            ),
            "parsed": SampleResponse(
                metric="total_orders",
                value=100000
            ),
            "parsing_error": None
        }

        with patch(
            "core.llm_service.get_structured_llm",
            return_value=mock_structured_llm
        ):

            result = service.invoke_structured(
                "Return total orders",
                SampleResponse
            )

        assert isinstance(
            result,
            SampleResponse
        )

        assert result.metric == "total_orders"
        assert result.value == 100000

        print("Structured Invocation: PASS")

        # ======================================
        # TEST 6: TIMEOUT HANDLING
        # ======================================

        mock_llm.invoke.side_effect = TimeoutError(
            "Request timed out"
        )

        with patch(
            "core.llm_service.get_llm",
            return_value=mock_llm
        ):

            with pytest.raises(LLMTimeoutError):

                service.invoke(
                    "Timeout test"
                )

        mock_llm.invoke.side_effect = None

        print("Timeout Classification: PASS")

        # ======================================
        # TEST 7: EMPTY RESPONSE
        # ======================================

        mock_llm.invoke.return_value = AIMessage(
            content=""
        )

        with patch(
            "core.llm_service.get_llm",
            return_value=mock_llm
        ):

            with pytest.raises(LLMResponseError):

                service.invoke(
                    "Empty response test"
                )

        print("Empty Response Handling: PASS")

        # ======================================
        # TEST 8: STRUCTURED PARSING ERROR
        # ======================================

        mock_structured_llm.invoke.return_value = {
            "raw": AIMessage(
                content="Invalid JSON"
            ),
            "parsed": None,
            "parsing_error": ValueError(
                "Invalid JSON"
            )
        }

        with patch(
            "core.llm_service.get_structured_llm",
            return_value=mock_structured_llm
        ):

            with pytest.raises(LLMResponseError):

                service.invoke_structured(
                    "Invalid structured response",
                    SampleResponse
                )

        print("Structured Parsing Error: PASS")

        # ======================================
        # TEST 9: USAGE TRACKING
        # ======================================

        summary = service.get_usage_summary()

        assert summary["total_requests"] == 6
        assert summary["successful_requests"] == 3
        assert summary["failed_requests"] == 3

        assert summary["input_tokens"] == 40
        assert summary["output_tokens"] == 20
        assert summary["total_tokens"] == 60

        assert summary["success_rate_percent"] == 50.0

        print("Usage Tracker Integration: PASS")

        # ======================================
        # TEST 10: RATE LIMIT ACCOUNTING
        # ======================================

        rate_summary = service.get_rate_limit_summary()

        assert rate_summary["rpm_used"] == 6
        assert rate_summary["rpd_used"] == 6

        print("Rate Limit Accounting: PASS")

        # ======================================
        # TEST 11: RATE LIMIT REJECTION
        # ======================================

        restricted_limiter = RateLimiter(
            rpm=1,
            tpm=100000,
            rpd=10
        )

        restricted_limiter.acquire(100)

        with (
            patch(
                "core.llm_service.rate_limiter",
                restricted_limiter
            ),
            patch(
                "core.llm_service.get_llm"
            ) as blocked_llm
        ):

            with pytest.raises(
                RateLimitExceededError
            ):

                service.invoke(
                    "Blocked request"
                )

            blocked_llm.return_value.invoke.assert_not_called()

        assert (
            service.get_usage_summary()["total_requests"]
            == 6
        )

        print("Rate Limit Rejection: PASS")

        # ======================================
        # DISPLAY SUMMARY
        # ======================================

        print("\n===== USAGE SUMMARY =====\n")

        for key, value in summary.items():

            print(f"{key}: {value}")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_llm_service()