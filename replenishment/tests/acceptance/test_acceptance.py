from io import BytesIO

import pytest

from app.extensions import db
from app.db_models import SKU, Store

from app.replenish import (
    calculate_safety_stock,
    calculate_reorder_point
)


def test_t01_negative_units_rejected(client):

    sku = SKU(
        sku_id="T001",
        category="Grocery",
        case_pack=10,
        moq=20,
        lead_time_days=5,
        unit_cost=60.00
    )

    store = Store(
        store_id="TSTORE",
        format="standard",
        region="Tamil Nadu"
    )

    db.session.add_all([sku, store])
    db.session.commit()

    csv_data = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "T001,TSTORE,2026-11-23,-3,180\n"
    )

    response = client.post(
        "/api/v1/sales/import",
        data={
            "file": (
                BytesIO(csv_data.encode("utf-8")),
                "negative_sales.csv"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["rows_loaded"] == 0
    assert result["rows_rejected"] == 1
    assert "negative units" in " ".join(result["reasons"]).lower()


def test_t02_safety_stock_calculation():

    safety_stock = calculate_safety_stock(
        sigma_daily=4,
        lead_time_days=5
    )

    assert safety_stock == pytest.approx(14.76)

    reorder_point = calculate_reorder_point(
        daily_demand=10,
        lead_time_days=5,
        safety_stock=safety_stock
    )

    assert reorder_point == pytest.approx(64.76)
