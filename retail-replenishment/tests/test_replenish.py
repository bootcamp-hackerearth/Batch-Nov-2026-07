
from datetime import datetime

from app.models.sku import SKU
from app.replenish.rules import recommend_replenishment


def create_sku():
    return SKU(
        sku_id="SKU101",
        category="Beverages",
        case_pack=12,
        moq=24,
        lead_time_days=5,
        unit_cost=100.0,
    )


def test_creates_replenishment_recommendation():
    recommendation = recommend_replenishment(
        sku=create_sku(),
        store_id="STORE01",
        forecast_units_8w=560,
        sigma_daily=3,
        on_hand=20,
        on_order=10,
        rec_id="REC001",
        created_at=datetime.now(),
    )

    assert recommendation is not None
    assert recommendation.order_qty == 552
    assert recommendation.order_value == 55200
    assert recommendation.status == "pending"


def test_no_recommendation_when_stock_is_sufficient():
    recommendation = recommend_replenishment(
        sku=create_sku(),
        store_id="STORE01",
        forecast_units_8w=560,
        sigma_daily=3,
        on_hand=100,
        on_order=0,
        rec_id="REC002",
        created_at=datetime.now(),
    )

    assert recommendation is None


def test_order_quantity_respects_case_pack():
    recommendation = recommend_replenishment(
        sku=create_sku(),
        store_id="STORE01",
        forecast_units_8w=560,
        sigma_daily=3,
        on_hand=20,
        on_order=10,
        rec_id="REC003",
        created_at=datetime.now(),
    )

    assert recommendation.order_qty % 12 == 0
    assert recommendation.order_qty >= 24


def test_order_below_threshold_is_auto_approved():
    recommendation = recommend_replenishment(
        sku=create_sku(),
        store_id="STORE01",
        forecast_units_8w=100,
        sigma_daily=1,
        on_hand=0,
        on_order=0,
        rec_id="REC004",
        created_at=datetime.now(),
    )

    assert recommendation.status == "auto_approved"
