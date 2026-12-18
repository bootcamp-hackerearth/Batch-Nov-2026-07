from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

import pytest

from replenishment_rules.approval import (
    calculate_order_value,
    determine_approval_status,
    approve_recommendation,
    reject_recommendation
)


@dataclass
class Recommendation:
    order_value: Decimal
    status: str = "pending"
    approver: str | None = None
    reason: str | None = None
    decided_at: datetime | None = None


@pytest.fixture
def recommendation():
    return Recommendation(
        order_value=Decimal("60000.00")
    )


# Order value calculation tests

def test_calculate_order_value():
    result = calculate_order_value(
        546, Decimal("60.00")
    )

    assert result == Decimal("32760.00")


def test_decimal_precision():
    result = calculate_order_value(
        3, Decimal("10.15")
    )

    assert result == Decimal("30.45")


def test_zero_order_quantity():
    assert calculate_order_value(
        0, Decimal("60.00")
    ) == Decimal("0.00")


def test_negative_order_quantity():
    with pytest.raises(ValueError):
        calculate_order_value(
            -10, Decimal("60.00")
        )


def test_negative_unit_cost():
    with pytest.raises(ValueError):
        calculate_order_value(
            10, Decimal("-60.00")
        )


def test_invalid_quantity_type():
    with pytest.raises(ValueError):
        calculate_order_value(
            10.5, Decimal("60.00")
        )


def test_invalid_unit_cost_type():
    with pytest.raises(ValueError):
        calculate_order_value(10, 60.00)


def test_invalid_unit_cost_precision():
    with pytest.raises(ValueError):
        calculate_order_value(
            10, Decimal("60.123")
        )


def test_non_finite_unit_cost():
    with pytest.raises(ValueError):
        calculate_order_value(
            10, Decimal("NaN")
        )


# Initial approval status tests

def test_below_approval_threshold():
    assert determine_approval_status(
        Decimal("49999.00")
    ) == "auto_approved"


def test_exact_approval_threshold():
    assert determine_approval_status(
        Decimal("50000.00")
    ) == "auto_approved"


def test_above_approval_threshold():
    assert determine_approval_status(
        Decimal("50001.00")
    ) == "pending"


def test_approval_threshold_decimal_boundary():
    assert determine_approval_status(
        Decimal("50000.01")
    ) == "pending"


def test_negative_order_value():
    with pytest.raises(ValueError):
        determine_approval_status(
            Decimal("-100.00")
        )


def test_invalid_order_value_type():
    with pytest.raises(ValueError):
        determine_approval_status("50000")


def test_non_finite_order_value():
    with pytest.raises(ValueError):
        determine_approval_status(
            Decimal("Infinity")
        )


# Manual approval and rejection tests

def test_approve_recommendation(recommendation):
    result = approve_recommendation(
        recommendation, "Antony"
    )

    assert result.status == "approved"
    assert result.approver == "Antony"
    assert isinstance(result.decided_at, datetime)


def test_reject_recommendation(recommendation):
    result = reject_recommendation(
        recommendation,
        "Antony",
        "Insufficient budget"
    )

    assert result.status == "rejected"
    assert result.approver == "Antony"
    assert result.reason == "Insufficient budget"
    assert isinstance(result.decided_at, datetime)


def test_original_recommendation_unchanged(
    recommendation
):
    approve_recommendation(
        recommendation, "Antony"
    )

    assert recommendation.status == "pending"
    assert recommendation.approver is None


def test_approve_already_processed_recommendation():
    recommendation = Recommendation(
        order_value=Decimal("60000.00"),
        status="approved"
    )

    with pytest.raises(ValueError):
        approve_recommendation(
            recommendation, "Antony"
        )


def test_reject_already_processed_recommendation():
    recommendation = Recommendation(
        order_value=Decimal("60000.00"),
        status="rejected"
    )

    with pytest.raises(ValueError):
        reject_recommendation(
            recommendation,
            "Antony",
            "Insufficient budget"
        )


def test_approver_required(recommendation):
    with pytest.raises(ValueError):
        approve_recommendation(
            recommendation, ""
        )


def test_rejection_reason_required(recommendation):
    with pytest.raises(ValueError):
        reject_recommendation(
            recommendation, "Antony", ""
        )