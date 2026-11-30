import pytest

from datetime import timedelta
from unittest.mock import patch

from core.rate_limiter import (
    RateLimiter,
    RateLimitExceededError,
    rate_limiter
)

from core.llm_config import get_llm_config


def test_rate_limiter():

    print("\n===== RATE LIMITER TEST =====\n")

    # ==========================================
    # TEST 1: INITIAL STATISTICS
    # ==========================================

    limiter = RateLimiter(
        rpm=3,
        tpm=1000,
        rpd=10
    )

    summary = limiter.get_summary()

    assert summary["rpm_used"] == 0
    assert summary["tpm_used"] == 0
    assert summary["rpd_used"] == 0

    print("Initial Statistics: PASS")

    # ==========================================
    # TEST 2: VALID REQUEST
    # ==========================================

    limiter.acquire(
        estimated_tokens=100
    )

    summary = limiter.get_summary()

    assert summary["rpm_used"] == 1
    assert summary["tpm_used"] == 100
    assert summary["rpd_used"] == 1

    print("Valid Request: PASS")

    # ==========================================
    # TEST 3: RPM LIMIT
    # ==========================================

    limiter.acquire(100)
    limiter.acquire(100)

    with pytest.raises(
        RateLimitExceededError,
        match="Requests per minute"
    ):

        limiter.acquire(100)

    print("RPM Limit Enforcement: PASS")

    # ==========================================
    # TEST 4: TPM LIMIT
    # ==========================================

    token_limiter = RateLimiter(
        rpm=10,
        tpm=500,
        rpd=20
    )

    token_limiter.acquire(400)

    with pytest.raises(
        RateLimitExceededError,
        match="Tokens per minute"
    ):

        token_limiter.acquire(200)

    print("TPM Limit Enforcement: PASS")

    # ==========================================
    # TEST 5: RPD LIMIT
    # ==========================================

    daily_limiter = RateLimiter(
        rpm=10,
        tpm=10000,
        rpd=2
    )

    daily_limiter.acquire(100)
    daily_limiter.acquire(100)

    with pytest.raises(
        RateLimitExceededError,
        match="Daily request"
    ):

        daily_limiter.acquire(100)

    print("RPD Limit Enforcement: PASS")

    # ==========================================
    # TEST 6: ROLLING WINDOW RESET
    # ==========================================

    with patch(
        "core.rate_limiter.monotonic",
        return_value=100.0
    ):

        window_limiter = RateLimiter(
            rpm=1,
            tpm=100,
            rpd=10
        )

        window_limiter.acquire(100)

        with pytest.raises(
            RateLimitExceededError
        ):

            window_limiter.acquire(100)

    with patch(
        "core.rate_limiter.monotonic",
        return_value=161.0
    ):

        window_limiter.acquire(100)

        summary = window_limiter.get_summary()

        assert summary["rpm_used"] == 1
        assert summary["tpm_used"] == 100
        assert summary["rpd_used"] == 2

    print("Rolling Window Reset: PASS")

    # ==========================================
    # TEST 7: DAILY QUOTA RESET
    # ==========================================

    next_day = (
        daily_limiter._get_current_day()
        + timedelta(days=1)
    )

    with patch.object(
        daily_limiter,
        "_get_current_day",
        return_value=next_day
    ):

        summary = daily_limiter.get_summary()

        assert summary["rpd_used"] == 0
        assert summary["rpd_remaining"] == 2

        daily_limiter.acquire(100)

        assert (
            daily_limiter.get_summary()["rpd_used"]
            == 1
        )

    print("Daily Quota Reset: PASS")

    # ==========================================
    # TEST 8: INVALID VALUES
    # ==========================================

    with pytest.raises(ValueError):

        RateLimiter(
            rpm=0,
            tpm=1000,
            rpd=10
        )

    with pytest.raises(ValueError):

        limiter.acquire(-100)

    print("Invalid Values Rejection: PASS")

    # ==========================================
    # TEST 9: REJECTED REQUEST ACCOUNTING
    # ==========================================

    summary = limiter.get_summary()

    assert summary["rpm_used"] == 3
    assert summary["rpd_used"] == 3
    assert summary["tpm_used"] == 300

    print("Rejected Request Accounting: PASS")

    # ==========================================
    # TEST 10: ACTUAL CONFIGURATION
    # ==========================================

    config = get_llm_config()

    assert rate_limiter.rpm == config.llm_rpm
    assert rate_limiter.tpm == config.llm_tpm
    assert rate_limiter.rpd == config.llm_rpd

    print("Configuration Integration: PASS")

    # ==========================================
    # DISPLAY SUMMARY
    # ==========================================

    print("\n===== ACTUAL RATE LIMIT CONFIGURATION =====\n")

    for key, value in rate_limiter.get_summary().items():

        print(f"{key}: {value}")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_rate_limiter()