import pytest

from app.extensions import db
from app.db_models import (
    SKU, Store, ReplenishmentRec, Approval
)

from app.approval.audit import audit_automatic_approvals


@pytest.fixture
def recommendation(app):
    db.session.add(SKU(
        sku_id="P001",
        product_name="Colgate Toothpaste",
        category="Personal Care",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=65
    ))

    db.session.add(Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    ))

    db.session.flush()

    rec = ReplenishmentRec(
        sku_id="P001",
        store_id="S001",
        reorder_point=300,
        safety_stock=40,
        order_qty=120,
        order_value=7800,
        status="auto_approved",
        drivers=["Low inventory"]
    )

    db.session.add(rec)
    db.session.commit()

    return rec


def test_automatic_audit(recommendation):
    assert audit_automatic_approvals() == 1

    approval = Approval.query.first()

    assert approval.approver == "system"
    assert approval.decision == "approve"
    assert approval.rec_id == recommendation.rec_id


def test_duplicate_audit(recommendation):
    audit_automatic_approvals()

    assert audit_automatic_approvals() == 0
    assert Approval.query.count() == 1


def test_pending_not_audited(recommendation):
    recommendation.status = "pending"
    db.session.commit()

    assert audit_automatic_approvals() == 0