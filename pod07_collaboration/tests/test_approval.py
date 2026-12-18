
import pytest
from dataclasses import dataclass

from replenishment_rules.approval import (
    approve_recommendation,
    reject_recommendation,
)


@dataclass
class Recommendation:
    rec_id: str
    status: str
    approver: str = None
    decided_at: datetime = None
    reason: str = None


@pytest.fixture
def pending_recommendation():
    return Recommendation(
        rec_id="REC001",
        status="pending"
    )


def test_approve_recommendation(pending_recommendation):
    result = approve_recommendation(
        pending_recommendation,
        "manager"
    )

    assert result.status == "approved"
    assert result.rec_id == "REC001"


def test_reject_recommendation(pending_recommendation):
    result = reject_recommendation(
        pending_recommendation,
        "manager",
        "Insufficient budget"
    )

    assert result.status == "rejected"
    assert result.rec_id == "REC001"


def test_original_recommendation_unchanged(pending_recommendation):
    approve_recommendation(
        pending_recommendation,
        "manager"
    )

    assert pending_recommendation.status == "pending"


def test_approve_already_processed_recommendation():
    recommendation = Recommendation("REC002", "approved")

    with pytest.raises(ValueError):
        approve_recommendation(recommendation, "manager")


def test_reject_already_processed_recommendation():
    recommendation = Recommendation("REC003", "rejected")

    with pytest.raises(ValueError):
        reject_recommendation(
            recommendation,
            "manager",
            "Invalid recommendation"
        )


def test_approver_required(pending_recommendation):
    with pytest.raises(ValueError):
        approve_recommendation(
            pending_recommendation,
            ""
        )


def test_rejection_reason_required(pending_recommendation):
    with pytest.raises(ValueError):
        reject_recommendation(
            pending_recommendation,
            "manager",
            ""
        )
