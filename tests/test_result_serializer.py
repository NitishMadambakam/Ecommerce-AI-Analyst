import json
import pytest

from decimal import Decimal
from datetime import date, datetime, time

from core.result_serializer import result_serializer


# ==========================================
# INDIVIDUAL DATA TYPES
# ==========================================

@pytest.mark.parametrize(
    "value, expected",
    [
        (100000, 100000),

        (25.75, 25.75),

        (Decimal("12500.50"), "12500.50"),

        (Decimal("0.00"), "0.00"),

        (Decimal("-250.75"), "-250.75"),

        (date(2026, 10, 1), "2026-10-01"),

        (
            datetime(2026, 10, 1, 10, 30),
            "2026-10-01T10:30:00"
        ),

        (time(10, 30), "10:30:00"),

        (True, True),

        (False, False),

        (None, None),

        ("Delivered", "Delivered")
    ]
)
def test_serialize_value(value, expected):

    actual = result_serializer.serialize_value(
        value
    )

    assert actual == expected

    assert type(actual) is type(expected)


# ==========================================
# DECIMAL PRECISION
# ==========================================

def test_decimal_precision():

    value = Decimal(
        "12345678901234567890.123456789"
    )

    result = result_serializer.serialize_value(
        value
    )

    assert Decimal(result) == value


# ==========================================
# INVALID NUMERIC VALUES
# ==========================================

@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("NaN"),
        Decimal("Infinity")
    ]
)
def test_invalid_numeric_values(value):

    with pytest.raises(ValueError):

        result_serializer.serialize_value(value)


# ==========================================
# UNSUPPORTED DATA TYPE
# ==========================================

def test_unsupported_type():

    with pytest.raises(TypeError):

        result_serializer.serialize_value(
            object()
        )


# ==========================================
# SINGLE ROW
# ==========================================

def test_serialize_row():

    row = {
        "order_id": 101,
        "revenue": Decimal("2500.50"),
        "order_date": date(2026, 10, 1),
        "delivery_date": None
    }

    result = result_serializer.serialize_row(
        row
    )

    assert result == {
        "order_id": 101,
        "revenue": "2500.50",
        "order_date": "2026-10-01",
        "delivery_date": None
    }


# ==========================================
# MULTIPLE ROWS
# ==========================================

def test_serialize_rows():

    rows = [
        {
            "month": "2025-01",
            "revenue": Decimal("250000.50")
        },
        {
            "month": "2025-02",
            "revenue": Decimal("300000.75")
        }
    ]

    result = result_serializer.serialize_rows(
        rows
    )

    assert len(result) == 2

    assert result[0]["revenue"] == "250000.50"

    assert result[1]["revenue"] == "300000.75"


# ==========================================
# EMPTY RESULTS
# ==========================================

def test_empty_rows():

    result = result_serializer.serialize_rows(
        []
    )

    assert result == []


# ==========================================
# INVALID INPUT
# ==========================================

def test_invalid_row():

    with pytest.raises(TypeError):

        result_serializer.serialize_row(
            "invalid"
        )


def test_invalid_rows():

    with pytest.raises(TypeError):

        result_serializer.serialize_rows(
            "invalid"
        )


# ==========================================
# COMPLETE RESULT
# ==========================================

def test_complete_result():

    raw_result = {
        "columns": ["total_orders", "revenue"],
        "rows": [
            {
                "total_orders": 100000,
                "revenue": Decimal("25000000.75")
            }
        ],
        "row_count": 1,
        "execution_time_seconds": 0.025
    }

    result = result_serializer.serialize_result(
        raw_result
    )

    assert result["row_count"] == 1

    assert result["rows"][0]["total_orders"] == 100000

    assert result["rows"][0]["revenue"] == (
        "25000000.75"
    )

    assert result["execution_time_seconds"] == 0.025


# ==========================================
# JSON COMPATIBILITY
# ==========================================

def test_json_compatibility():

    raw_result = {
        "columns": [
            "order_id",
            "amount",
            "order_date"
        ],
        "rows": [
            {
                "order_id": 101,
                "amount": Decimal("1500.50"),
                "order_date": datetime(
                    2026, 10, 1, 10, 30
                )
            }
        ],
        "row_count": 1,
        "execution_time_seconds": 0.01
    }

    serialized = result_serializer.serialize_result(
        raw_result
    )

    json_string = json.dumps(
        serialized,
        allow_nan=False
    )

    decoded = json.loads(json_string)

    assert decoded == serialized