import pytest

from core.usage_tracker import UsageTracker


def test_usage_tracker():

    print("\n===== TOKEN USAGE TRACKER TEST =====\n")

    tracker = UsageTracker()

    # ==========================================
    # TEST 1: INITIAL STATISTICS
    # ==========================================

    summary = tracker.get_summary()

    assert summary["total_requests"] == 0
    assert summary["total_tokens"] == 0

    print("Initial Statistics: PASS")

    # ==========================================
    # TEST 2: SUCCESSFUL REQUEST
    # ==========================================

    tracker.record_success(
        usage_metadata={
            "input_tokens": 100,
            "output_tokens": 50,
            "total_tokens": 150
        },
        latency_seconds=1.5
    )

    summary = tracker.get_summary()

    assert summary["total_requests"] == 1
    assert summary["successful_requests"] == 1
    assert summary["total_tokens"] == 150

    print("Successful Request Tracking: PASS")

    # ==========================================
    # TEST 3: MULTIPLE REQUESTS
    # ==========================================

    tracker.record_success(
        usage_metadata={
            "input_tokens": 200,
            "output_tokens": 100,
            "total_tokens": 300
        },
        latency_seconds=2.5
    )

    summary = tracker.get_summary()

    assert summary["total_requests"] == 2
    assert summary["input_tokens"] == 300
    assert summary["output_tokens"] == 150
    assert summary["total_tokens"] == 450

    print("Cumulative Token Tracking: PASS")

    # ==========================================
    # TEST 4: FAILED REQUEST
    # ==========================================

    tracker.record_failure(
        latency_seconds=0.5
    )

    summary = tracker.get_summary()

    assert summary["total_requests"] == 3
    assert summary["successful_requests"] == 2
    assert summary["failed_requests"] == 1

    print("Failed Request Tracking: PASS")

    # ==========================================
    # TEST 5: LATENCY CALCULATION
    # ==========================================

    assert summary["total_latency_seconds"] == 4.5
    assert summary["average_latency_seconds"] == 1.5

    print("Latency Calculation: PASS")

    # ==========================================
    # TEST 6: SUCCESS RATE
    # ==========================================

    assert summary["success_rate_percent"] == 66.67

    print("Success Rate Calculation: PASS")

    # ==========================================
    # TEST 7: MISSING TOKEN METADATA
    # ==========================================

    tracker.record_success(
        usage_metadata=None,
        latency_seconds=1.0
    )

    summary = tracker.get_summary()

    assert summary["total_requests"] == 4
    assert summary["total_tokens"] == 450

    print("Missing Metadata Handling: PASS")

    # ==========================================
    # TEST 8: INVALID VALUES
    # ==========================================

    with pytest.raises(ValueError):

        tracker.record_failure(
            latency_seconds=-1
        )

    with pytest.raises(ValueError):

        tracker.record_success(
            usage_metadata={
                "input_tokens": -100
            },
            latency_seconds=1.0
        )

    print("Invalid Values Rejection: PASS")

    # ==========================================
    # DISPLAY SUMMARY
    # ==========================================

    print("\n===== USAGE SUMMARY =====\n")

    for key, value in tracker.get_summary().items():

        print(f"{key}: {value}")

    # ==========================================
    # TEST 9: RESET STATISTICS
    # ==========================================

    tracker.reset()

    summary = tracker.get_summary()

    assert summary["total_requests"] == 0
    assert summary["total_tokens"] == 0
    assert summary["failed_requests"] == 0

    print("\nReset Statistics: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_usage_tracker()