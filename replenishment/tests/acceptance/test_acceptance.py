"""BRD section 18: acceptance tests T-01 to T-09, one test per row, plus an end-to-end demo.

T-08 and T-09 are written at the workflow level: the HTTP endpoint is not built yet, so
the tests check the status_code each error carries (400 and 409) and that nothing changes.
"""
import io
import uuid
from decimal import Decimal

import pytest

from app.accuracy.wape import wape
from app.approval.workflow import ApprovalWorkflow, InMemoryRecommendationStore, NotPending, ReasonRequired
from app.ingest.importer import import_sales
from app.jobs.pipeline import ReplenishmentPipeline
from app.models.runner import to_forecast_rows
from app.replenish.rules import ReorderDecision, approval_status, calc_safety_stock, order_quantity, reorder_decision


def test_t01_negative_units_rejected():
    text = "sku_id,store_id,sale_date,units,net_sales\nS1,ST1,2026-12-01,-3,-90.00\nS1,ST1,2026-12-02,2,60.00\n"
    result = import_sales(io.StringIO(text))
    assert result.rows_rejected == 1 and "negative units" in result.reasons[0]
    assert result.rows_loaded == 1                                           # the rejected row is not counted


def test_t02_safety_stock_calculation():
    assert calc_safety_stock(sigma_daily=4, lead_time_days=5) == 14.76
    d = reorder_decision(412, 4, 5, 12, 6, 45, 20, 10)
    assert d is not None and d.safety_stock == 14.76
    assert d.reorder_point == round(412 / 56 * 5 + 14.76, 2)                # reorder_point uses this value


def test_t03_case_pack_rounding():
    assert order_quantity(raw=23, moq=0, case_pack=6) == 24
    d = reorder_decision(28, 0, 60, 0, 6, 10, 5, 0)                          # raw order works out to 23
    assert d is not None and d.order_qty == 24


def test_t04_approval_threshold_boundary():
    assert approval_status(Decimal("50000.00")) == "auto_approved"


def test_t05_approval_threshold_above():
    assert approval_status(Decimal("50001.00")) == "pending"


def test_t06_wape_calculation():
    actuals, forecasts = [10, 12], [9, 15]
    assert sum(abs(a - f) for a, f in zip(actuals, forecasts)) == 4 and sum(actuals) == 22
    assert wape(actuals, forecasts) == 18.2


def test_t07_new_product_flag(forecasts, weekly_units):
    rows = [r for r in to_forecast_rows(uuid.uuid4(), forecasts) if r.sku_id == "SKU009" and r.store_id == "ST01"]
    assert sum(1 for (s, st, _w) in weekly_units if (s, st) == ("SKU009", "ST01")) == 5          # 5 weeks of history
    bev = [u for (sku, _st, _w), u in weekly_units.items() if sku in ("SKU001", "SKU002", "SKU003")]
    expected = Decimal(str(sum(bev) / len(bev) * 0.8)).quantize(Decimal("0.01"))
    assert rows and all(r.provisional and r.units == expected for r in rows)


@pytest.fixture
def pending_rec():
    workflow = ApprovalWorkflow(InMemoryRecommendationStore())
    rec = workflow.submit("S1", "ST1", ReorderDecision(7.36, 14.76, 51.55, 24, Decimal("60000"), "x"))
    return workflow, rec


def test_t08_reject_without_reason(pending_rec):
    workflow, rec = pending_rec
    with pytest.raises(ReasonRequired) as caught:
        workflow.decide(rec.rec_id, "reject", "cm_priya", "")
    assert caught.value.status_code == 400 and rec.status == "pending"


def test_t09_decision_on_a_decided_recommendation(pending_rec):
    workflow, rec = pending_rec
    workflow.decide(rec.rec_id, "approve", "cm_priya")
    with pytest.raises(NotPending) as caught:
        workflow.decide(rec.rec_id, "approve", "cm_priya")
    assert caught.value.status_code == 409 and rec.status == "approved"


@pytest.mark.slow
def test_end_to_end_demo(sample_dir):
    """The whole sprint: retrain, recommend, approve one, reject one, refuse a repeat."""
    pipeline = ReplenishmentPipeline(str(sample_dir), None)
    assert "240 forecast rows" in pipeline.retrain_and_forecast()
    assert "20 recommendations (3 pending approval)" in pipeline.generate_recommendations()
    pending = pipeline.workflow.list_by_status("pending")
    assert pipeline.workflow.decide(pending[0].rec_id, "approve", "cm_priya").status == "approved"
    assert pipeline.workflow.decide(pending[1].rec_id, "reject", "cm_priya", "Over budget").status == "rejected"
    with pytest.raises(NotPending):
        pipeline.workflow.decide(pending[0].rec_id, "approve", "cm_priya")
    assert len(pipeline.workflow.list_by_status("pending")) == 1
