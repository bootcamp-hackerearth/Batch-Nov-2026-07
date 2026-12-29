from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Inventory,
    Forecast,
    ForecastRun,
    Approval,
    ReplenishmentRec,
    SalesDaily
)

from app.replenish.generator import (
    generate_recommendations,
    estimate_weekly_demand
)

from app.approval.audit import (
    audit_automatic_approvals
)


@pytest.fixture
def replenishment_data(app):
    sku = SKU(
        sku_id="P001",
        product_name="Test Rice",
        category="Grocery",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=10
    )

    store = Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    )

    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add_all([sku, store, run])
    db.session.flush()

    run.status = "completed"
    run.active_slot = None

    inventory = Inventory(
        sku_id="P001",
        store_id="S001",
        on_hand=0,
        on_order=0
    )

    db.session.add(inventory)

    for i in range(8):
        db.session.add(Forecast(
            run_id=run.run_id,
            sku_id="P001",
            store_id="S001",
            week_start=date(2026, 12, 28) + timedelta(weeks=i),
            model="baseline",
            units=350,
            provisional=False
        ))

    db.session.commit()

    return sku


def test_atomic_auto_approval(replenishment_data):
    result = generate_recommendations()

    assert result["created"] == 1
    assert result["auto_approved"] == 1

    recommendation = ReplenishmentRec.query.one()
    approval = Approval.query.one()

    assert recommendation.status == "auto_approved"
    assert approval.rec_id == recommendation.rec_id
    assert approval.approver == "system"
    assert approval.decision == "approve"


def test_pending_has_no_automatic_approval(
    replenishment_data
):
    replenishment_data.unit_cost = Decimal("1000")

    db.session.commit()

    result = generate_recommendations()

    assert result["pending"] == 1
    assert Approval.query.count() == 0

    assert (
        ReplenishmentRec.query.one().status
        == "pending"
    )


def test_duplicate_generation(replenishment_data):
    generate_recommendations()

    result = generate_recommendations()

    assert result["created"] == 0
    assert result["skipped"] == 1

    assert ReplenishmentRec.query.count() == 1
    assert Approval.query.count() == 1


def test_atomic_rollback(
    replenishment_data, monkeypatch
):
    def failing_approval(recommendation):
        db.session.flush()

        raise RuntimeError(
            "Simulated approval failure"
        )

    monkeypatch.setattr(
        "app.replenish.generator."
        "create_automatic_approval",
        failing_approval
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated approval failure"
    ):
        generate_recommendations()

    assert ReplenishmentRec.query.count() == 0
    assert Approval.query.count() == 0


def test_existing_audit_is_idempotent(
    replenishment_data
):
    generate_recommendations()

    created = audit_automatic_approvals()

    assert created == 0
    assert Approval.query.count() == 1


def test_sufficient_inventory(replenishment_data):
    inventory = Inventory.query.one()

    inventory.on_hand = 1000

    db.session.commit()

    result = generate_recommendations()

    assert result["not_required"] == 1
    assert ReplenishmentRec.query.count() == 0
    assert Approval.query.count() == 0


def test_order_quantity_and_value(
    replenishment_data
):
    generate_recommendations()

    recommendation = ReplenishmentRec.query.one()

    assert recommendation.order_qty == 2808

    assert recommendation.order_value == Decimal(
        "28080.00"
    )


def test_eight_week_demand(replenishment_data):
    forecasts = Forecast.query.order_by(Forecast.week_start).all()
    forecasts[-1].units = 700
    demand = estimate_weekly_demand(forecasts)

    assert demand == Decimal("393.75")


def test_incomplete_horizon(replenishment_data):
    db.session.delete(Forecast.query.first())
    db.session.commit()

    result = generate_recommendations()

    assert result["created"] == 0
    assert result["skipped"] == 1


def test_last_56_days(replenishment_data):
    last_sale = date(2026, 12, 29)

    for i in range(57):
        db.session.add(SalesDaily(
            sku_id="P001",
            store_id="S001",
            sale_date=last_sale - timedelta(days=i),
            units=0 if i < 28 else (10 if i < 56 else 10000),
            net_sales=0
        ))

    db.session.commit()

    result = generate_recommendations()
    assert result["created"] == 1

    rec = ReplenishmentRec.query.one()

    assert float(rec.safety_stock) == pytest.approx(21.83)
    assert len(rec.drivers) == 3
    assert "2800.00" in rec.drivers[0]
