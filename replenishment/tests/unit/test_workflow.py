"""F-07: approval workflow and its error hierarchy (BRD T-04, T-05, T-08, T-09)."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.approval.workflow import (
    ApprovalWorkflow, InMemoryRecommendationStore, InvalidRequest, NotPending, ReasonRequired,
    RecommendationStore, UnknownRecommendation, WorkflowError,
)
from app.replenish.rules import ReorderDecision

NOW = datetime(2026, 12, 3, 6, 0, tzinfo=timezone.utc)


def decision(value):
    return ReorderDecision(7.36, 14.76, 51.55, 24, Decimal(value), "x")


@pytest.fixture
def workflow():
    return ApprovalWorkflow(InMemoryRecommendationStore(), clock=lambda: NOW)


def test_error_hierarchy_and_status_codes():
    assert issubclass(ReasonRequired, InvalidRequest) and issubclass(InvalidRequest, WorkflowError)
    assert [c.status_code for c in (WorkflowError, InvalidRequest, ReasonRequired, UnknownRecommendation,
                                    NotPending)] == [400, 400, 400, 404, 409]


def test_the_store_interface_is_abstract():
    with pytest.raises(TypeError):
        RecommendationStore()                                                  # type: ignore[abstract]


@pytest.mark.parametrize("value, status", [("50000.00", "auto_approved"), ("50001.00", "pending")])
def test_submit_sets_status_from_the_threshold(workflow, value, status):       # T-04, T-05
    rec = workflow.submit("S1", "ST1", decision(value), ["a driver"])
    assert rec.status == status and rec.created_at == NOW and rec.drivers == ["a driver"]
    assert rec.reorder_point == Decimal("51.55") and rec.order_qty == 24


def test_approve_and_reject_flow(workflow):
    a = workflow.submit("S1", "ST1", decision("60000"))
    b = workflow.submit("S2", "ST1", decision("70000"))
    assert [r.rec_id for r in workflow.list_by_status("pending")] == [a.rec_id, b.rec_id]
    assert workflow.decide(a.rec_id, "approve", "cm_priya").status == "approved"
    assert workflow.decide(str(b.rec_id), " REJECT ", "cm_priya", "  Over   budget ").status == "rejected"
    history = workflow._store.approvals_for(b.rec_id)
    assert len(history) == 1 and history[0].reason == "Over budget" and history[0].decided_at == NOW
    assert workflow.list_by_status("pending") == []
    assert len(workflow.list_by_status()) == 2


@pytest.mark.parametrize("reason", ["", "   ", None])
def test_reject_without_reason_is_400_and_changes_nothing(workflow, reason):    # T-08
    rec = workflow.submit("S1", "ST1", decision("60000"))
    with pytest.raises(ReasonRequired) as caught:
        workflow.decide(rec.rec_id, "reject", "cm", reason)
    assert caught.value.status_code == 400
    assert rec.status == "pending" and workflow._store.approvals_for(rec.rec_id) == []


@pytest.mark.parametrize("action", ["approve", "reject"])
def test_deciding_twice_is_409_and_changes_nothing(workflow, action):         # T-09
    rec = workflow.submit("S1", "ST1", decision("60000"))
    workflow.decide(rec.rec_id, "approve", "cm")
    with pytest.raises(NotPending) as caught:
        workflow.decide(rec.rec_id, action, "cm", "second try")
    assert caught.value.status_code == 409
    assert rec.status == "approved" and len(workflow._store.approvals_for(rec.rec_id)) == 1


def test_auto_approved_is_final(workflow):
    rec = workflow.submit("S1", "ST1", decision("100"))
    with pytest.raises(NotPending):
        workflow.decide(rec.rec_id, "approve", "cm")


@pytest.mark.parametrize("rec_id", [uuid.uuid4(), "not-a-uuid"])
def test_unknown_id_is_404(workflow, rec_id):
    with pytest.raises(UnknownRecommendation) as caught:
        workflow.decide(rec_id, "approve", "cm")
    assert caught.value.status_code == 404


@pytest.mark.parametrize("args", [("maybe", "cm", "x"), ("approve", "  ", ""), (None, "cm", "")])
def test_bad_decision_or_approver_is_400(workflow, args):
    rec = workflow.submit("S1", "ST1", decision("60000"))
    with pytest.raises(InvalidRequest):
        workflow.decide(rec.rec_id, *args)
    assert rec.status == "pending"


def test_unknown_status_filter_is_400(workflow):
    with pytest.raises(InvalidRequest):
        workflow.list_by_status("bogus")
