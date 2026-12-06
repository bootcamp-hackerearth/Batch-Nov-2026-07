"""app/domain: the six table classes (TDD section 13)."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.domain.approval import Approval
from app.domain.forecast import Forecast
from app.domain.replenishment_rec import ALLOWED_TRANSITIONS, FINAL_STATUSES, ReplenishmentRec
from app.domain.sales_weekly import SalesWeekly
from app.domain.sku import SKU
from app.domain.store import Store


# ---- SKU
def test_sku_cleans_and_converts():
    sku = SKU("  SKU001 ", "Beverages", 6, 12, 5, "45.5")
    assert (sku.sku_id, sku.unit_cost) == ("SKU001", Decimal("45.50"))


@pytest.mark.parametrize("args, message", [
    (("A", "B", 0, 0, 5, 10), "case_pack"),
    (("A", "B", 6, -1, 5, 10), "moq"),
    (("A", "B", 6, 0, 0, 10), "lead_time_days"),
    (("A", "B", 6, 0, 61, 10), "lead_time_days"),
    (("A", "B", 6, 0, 5, -1), "unit_cost"),
    (("A", " ", 6, 0, 5, 10), "category"),
])
def test_sku_rejects_bad_values(args, message):
    with pytest.raises(ValueError, match=message):
        SKU(*args)


# ---- Store
def test_store_normalises_format():
    assert Store(" ST01 ", "Flagship", "South").format == "flagship"


@pytest.mark.parametrize("args", [("S1", "mega", "North"), ("", "standard", "North"), ("S1", "standard", " ")])
def test_store_rejects_bad_values(args):
    with pytest.raises(ValueError):
        Store(*args)


# ---- SalesWeekly
def test_sales_weekly_valid():
    row = SalesWeekly(" SKU001 ", "ST01", "2026-11-30", 25, "1250.5", 1, 0)
    assert row.sku_id == "SKU001" and row.net_sales == Decimal("1250.50")
    assert row.promo_flag is True and row.holiday_flag is False


@pytest.mark.parametrize("week, units", [("2026-12-01", 5), ("2026-11-30", -3), ("2026-11-30", 2.5)])
def test_sales_weekly_rejects_bad_values(week, units):
    with pytest.raises(ValueError):
        SalesWeekly("A", "B", week, units, 10)


# ---- Forecast
@pytest.mark.parametrize("model", ["baseline", "lgbm_Beverages", "category_average"])
def test_forecast_accepts_known_models(model):
    f = Forecast(str(uuid.uuid4()), "S", "ST", "2026-11-30", model, 31.256, True)
    assert f.units == Decimal("31.26") and isinstance(f.run_id, uuid.UUID) and f.provisional


def test_forecast_rejects_unknown_model_and_non_monday():
    with pytest.raises(ValueError, match="model"):
        Forecast(uuid.uuid4(), "S", "ST", "2026-11-30", "random", 5)
    with pytest.raises(ValueError, match="Monday"):
        Forecast(uuid.uuid4(), "S", "ST", "2026-12-01", "baseline", 5)


# ---- ReplenishmentRec
def make_rec(**changes):
    values = dict(rec_id=uuid.uuid4(), sku_id=" SKU001 ", store_id="ST01", created_at="2026-12-02T06:00:00",
                  reorder_point=58.4, safety_stock=14.756, order_qty=24, order_value=1080,
                  status="auto_approved", drivers=["Forecast next 8 weeks: 412 units"])
    values.update(changes)
    return ReplenishmentRec(**values)


def test_replenishment_rec_valid():
    rec = make_rec()
    assert rec.sku_id == "SKU001" and rec.safety_stock == Decimal("14.76")
    assert rec.created_at == datetime(2026, 12, 2, 6, tzinfo=timezone.utc)


@pytest.mark.parametrize("changes", [
    {"status": "done"}, {"order_qty": -1}, {"order_qty": 2.5}, {"order_value": -5},
    {"drivers": "text"}, {"drivers": ["ok", " "]},
])
def test_replenishment_rec_rejects_bad_values(changes):
    with pytest.raises(ValueError):
        make_rec(**changes)


def test_status_transition_table():
    assert ALLOWED_TRANSITIONS == {"pending": {"approved", "rejected"}}
    assert FINAL_STATUSES == {"approved", "rejected", "auto_approved"}


# ---- Approval
def test_approval_valid_and_reason_rules():
    ok = Approval(uuid.uuid4(), uuid.uuid4(), "cm_priya", "REJECT", " Over   budget ", "2026-12-02T09:30:00")
    assert ok.decision == "reject" and ok.reason == "Over budget"
    assert Approval(uuid.uuid4(), uuid.uuid4(), "cm", "approve", "", "2026-12-02T09:30:00").reason == ""


@pytest.mark.parametrize("decision, reason, message", [
    ("reject", "", "reason is required"), ("maybe", "x", "approve")])
def test_approval_rejects(decision, reason, message):
    with pytest.raises(ValueError, match=message):
        Approval(uuid.uuid4(), uuid.uuid4(), "cm", decision, reason, "2026-12-02T09:30:00")
