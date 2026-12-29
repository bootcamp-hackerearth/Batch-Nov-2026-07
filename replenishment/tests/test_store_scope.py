from datetime import date
import pytest

from app.extensions import db
from app.db_models import (
    SKU, Store, Inventory, SalesDaily, SalesWeekly, Forecast, ForecastRun,
    ForecastEvaluation, ForecastComparison, ReplenishmentRec, Approval, PurchaseOrder
)


@pytest.fixture
def network(app):
    monday = date(2026, 12, 21)
    sku = SKU(sku_id="P001", product_name="Test Rice", category="Grocery",
              case_pack=12, moq=12, lead_time_days=7, unit_cost=50)
    run = ForecastRun(status="queued", active_slot=1, horizon_weeks=8)
    db.session.add_all([sku, run, Store(store_id="S001", format="standard", region="Chennai"),
                        Store(store_id="S002", format="express", region="Coimbatore")])
    db.session.flush()
    run.status = "completed"
    run.active_slot = None
    db.session.add(ForecastEvaluation(
        run_id=run.run_id, category="Grocery", records=2,
        baseline_wape=26.6667, model_wape=16.6667, improvement_pct=37.5,
        selected_model="lightgbm", holdout_start=monday, holdout_end=monday
    ))
    for store, actual, baseline, model in [
        ("S001", 100, 160, 90), ("S002", 200, 180, 240)
    ]:
        key = dict(sku_id="P001", store_id=store)
        rec = ReplenishmentRec(**key, reorder_point=100, safety_stock=5,
                               order_qty=24, order_value=1200, status="auto_approved", drivers=["Test"])
        db.session.add_all([
            Inventory(**key, on_hand=50, on_order=0),
            SalesDaily(**key, sale_date=monday, units=actual, net_sales=actual * 50),
            SalesWeekly(**key, week_start=monday, units=actual, net_sales=actual * 50),
            Forecast(**key, run_id=run.run_id, week_start=date(2026,12,28),
                     model="lgbm_v1", units=model, provisional=False),
            ForecastComparison(**key, run_id=run.run_id, week_start=monday,
                               category="Grocery", actual_units=actual,
                               baseline_units=baseline, model_units=model, selected_model="lightgbm"),
            rec
        ])
        db.session.flush()
        db.session.add_all([
            Approval(rec_id=rec.rec_id, approver="system", decision="approve"),
            PurchaseOrder(rec_id=rec.rec_id, **key, order_qty=24, order_value=1200, status="placed")
        ])
    db.session.commit()


def test_dashboard_store(client, network):
    all_data = client.get("/api/v1/dashboard").get_json()
    s1 = client.get("/api/v1/dashboard?store_id=S001").get_json()
    s2 = client.get("/api/v1/dashboard?store_id=S002").get_json()
    assert s1["total_units"] == 100 and s2["total_units"] == 200
    assert s1["stores"] == 1 and all_data["stores"] == 2
    for name in ("total_units", "total_revenue", "inventory_records", "forecast_records",
                 "daily_sales_records", "weekly_sales_records", "auto_approved"):
        assert s1[name] + s2[name] == all_data[name]


@pytest.mark.parametrize("path", [
    "inventory?", "orders?", "approvals?", "recommendations?status=auto_approved&"
])
def test_filtered_lists(client, network, path):
    response = client.get(f"/api/v1/{path}store_id=S002")
    assert response.status_code == 200
    rows = response.get_json()
    assert len(rows) == 1 and rows[0]["store_id"] == "S002"


def test_store_sales_and_products(client, network):
    result = client.get("/api/v1/sales?store_id=S002").get_json()
    assert result["total"] == 1 and result["items"][0]["units"] == 200
    assert len(client.get("/api/v1/products?store_id=S002").get_json()) == 1


def test_store_diagnostic_retains_category_selection(client, network):
    result = client.get("/api/v1/accuracy/holdout?store_id=S002").get_json()
    row = result["categories"][0]
    assert row["baseline_wape"] == 10
    assert row["model_wape"] == row["selected_wape"] == 20
    assert row["selected_model"] == "lightgbm"
    assert result["selection_scope"] == "category"
    single = client.get("/api/v1/accuracy?category=Grocery&store_id=S002").get_json()
    assert single["accepted"] is True and single["selected_wape"] == 20


@pytest.mark.parametrize("path", [
    "dashboard", "sales", "products", "inventory", "orders", "approvals",
    "recommendations", "accuracy/holdout"
])
def test_unknown_store(client, path):
    assert client.get(f"/api/v1/{path}?store_id=UNKNOWN").status_code == 404
