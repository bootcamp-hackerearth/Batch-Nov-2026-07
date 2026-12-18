
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

import pytest

from replenishment_rules.approval import (
    calculate_order_value,
    determine_approval_status,
    approve_recommendation,
    reject_recommendation,
)
from replenishment_rules.config import APPROVAL_THRESHOLD_INR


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


@pytest.mark.parametrize(
    "order_qty, unit_cost",
    [
        (-10, Decimal("60.00")),
        (10, Decimal("-60.00")),
        (10.5, Decimal("60.00")),
        (10, 60.00),
        (10, Decimal("60.123")),
        (10, Decimal("NaN")),
        (10, Decimal("Infinity")),
    ],
)
def test_invalid_order_value_inputs(order_qty, unit_cost):
    with pytest.raises(ValueError):
        calculate_order_value(order_qty, unit_cost)


# Initial approval status tests

def test_below_approval_threshold():
    assert determine_approval_status(
        APPROVAL_THRESHOLD_INR - Decimal("1.00")
    ) == "auto_approved"


def test_exact_approval_threshold():
    assert determine_approval_status(
        APPROVAL_THRESHOLD_INR
    ) == "auto_approved"


def test_above_approval_threshold():
    assert determine_approval_status(
        APPROVAL_THRESHOLD_INR + Decimal("1.00")
    ) == "pending"


@pytest.mark.parametrize(
    "order_value",
    [
        Decimal("-100.00"),
        Decimal("NaN"),
        Decimal("Infinity"),
        "50000",
    ],
)
def test_invalid_order_values(order_value):
    with pytest.raises(ValueError):
        determine_approval_status(order_value)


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
        "Insufficient budget",
    )

    assert result.status == "rejected"
    assert result.approver == "Antony"
    assert result.reason == "Insufficient budget"
    assert isinstance(result.decided_at, datetime)


def test_original_recommendation_unchanged(recommendation):
    approve_recommendation(
        recommendation, "Antony"
    )

    assert recommendation.status == "pending"
    assert recommendation.approver is None


def test_approve_already_processed_recommendation():
    recommendation = Recommendation(
        order_value=Decimal("60000.00"),
        status="approved",
    )

    with pytest.raises(ValueError):
        approve_recommendation(
            recommendation, "Antony"
        )


def test_reject_already_processed_recommendation():
    recommendation = Recommendation(
        order_value=Decimal("60000.00"),
        status="rejected",
    )

    with pytest.raises(ValueError):
        reject_recommendation(
            recommendation,
            "Antony",
            "Insufficient budget",
        )


@pytest.mark.parametrize("approver", ["", " ", None, 123])
def test_invalid_approver(recommendation, approver):
    with pytest.raises(ValueError):
        approve_recommendation(
            recommendation, approver
        )


@pytest.mark.parametrize("reason", ["", " ", None, 123])
def test_invalid_rejection_reason(recommendation, reason):
    with pytest.raises(ValueError):
        reject_recommendation(
            recommendation, "Antony", reason
        )
