import pytest

from replenishment.app.entities import ReplenishmentRec
from replenishment.app.approval.workflow import (
    get_initial_status,
    apply_manager_decision
)


def create_recommendation(status="pending"):
    return ReplenishmentRec(
        "REC001", "PR001", "ST001",
        "2026-12-02", 100, 20, 50,
        60000, status, []
    )


def test_auto_approval():
    assert get_initial_status(40000) == "auto_approved"


def test_threshold_approval():
    assert get_initial_status(50000) == "auto_approved"


def test_pending_approval():
    assert get_initial_status(50001) == "pending"


def test_manager_approve():
    recommendation = create_recommendation()

    result = apply_manager_decision(recommendation, "approve")

    assert result == "approved"


def test_manager_reject():
    recommendation = create_recommendation()

    result = apply_manager_decision(
        recommendation, "reject", "Insufficient budget"
    )

    assert result == "rejected"


def test_reject_without_reason():
    recommendation = create_recommendation()

    with pytest.raises(ValueError, match="Rejection reason is required"):
        apply_manager_decision(recommendation, "reject")


def test_duplicate_approval():
    recommendation = create_recommendation("approved")

    with pytest.raises(ValueError, match="Only pending"):
        apply_manager_decision(recommendation, "approve")