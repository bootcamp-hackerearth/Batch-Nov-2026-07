"""Tests for the sales import API."""

from decimal import Decimal
from io import BytesIO

import pytest

from app import create_app
from app.db.models import SalesDaily, SalesWeekly, Sku, Store
from app.extensions import database


@pytest.fixture
def client(monkeypatch):
    """Create a Flask test client with a temporary SQLite database."""

    monkeypatch.setenv("DATABASE_URL", "sqlite://")

    app = create_app()
    app.config["TESTING"] = True

    with app.app_context():
        database.create_all()
        database.session.add_all([
            Sku(sku_id="SKU001", category="Food", case_pack=6, moq=0,
                lead_time_days=5, unit_cost=Decimal("10.00")),
            Store(store_id="STORE001", format="standard", region="South"),
        ])
        database.session.commit()

        with app.test_client() as client:
            yield client

        database.session.remove()
        database.drop_all()


def test_import_without_file_returns_400(client):
    """A request without a CSV file should return 400."""

    response = client.post("/api/v1/sales/import")

    assert response.status_code == 400


def test_import_with_wrong_header_returns_400(client):
    """A CSV with incorrect headers should return 400."""

    csv_content = b"product_id,store_id,quantity\nSKU001,STORE001,10"

    response = client.post(
        "/api/v1/sales/import",
        data={
            "file": (BytesIO(csv_content), "sales.csv"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400


def test_import_valid_csv_aggregates_weekly_sales(client):
    """Valid daily sales should be aggregated into weekly records."""

    csv_content = (
        b"sku_id,store_id,sale_date,units,net_sales\n"
        b"SKU001,STORE001,2026-12-07,5,50.00\n"
        b"SKU001,STORE001,2026-12-08,3,30.00\n"
    )

    response = client.post(
        "/api/v1/sales/import",
        data={
            "file": (BytesIO(csv_content), "sales.csv"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["rows_loaded"] == 2
    assert result["rows_rejected"] == 0
    assert result["reasons"] == []

    record = database.session.execute(
        database.select(SalesWeekly)
    ).scalar_one()

    assert record.sku_id == "SKU001"
    assert record.store_id == "STORE001"
    assert str(record.week_start) == "2026-12-07"
    assert record.units == 8
    assert record.net_sales == Decimal("80.00")
    assert record.promo_flag is False
    assert record.holiday_flag is False

def test_import_also_aggregates_daily_sales(client):
    """Daily sales should be stored separately for each date."""

    csv_content = (
        b"sku_id,store_id,sale_date,units,net_sales\n"
        b"SKU001,STORE001,2026-12-07,5,50.00\n"
        b"SKU001,STORE001,2026-12-07,3,30.00\n"
        b"SKU001,STORE001,2026-12-08,4,40.00\n"
    )

    response = client.post(
        "/api/v1/sales/import",
        data={
            "file": (BytesIO(csv_content), "sales.csv"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200

    records = database.session.execute(
        database.select(SalesDaily).order_by(SalesDaily.sale_date)
    ).scalars().all()

    assert len(records) == 2

    assert records[0].sale_date.isoformat() == "2026-12-07"
    assert records[0].units == 8
    assert records[0].net_sales == Decimal("80.00")

    assert records[1].sale_date.isoformat() == "2026-12-08"
    assert records[1].units == 4
    assert records[1].net_sales == Decimal("40.00")

def test_import_rejects_negative_units(client):
    """Rows with negative units should be rejected."""

    csv_content = (
        b"sku_id,store_id,sale_date,units,net_sales\n"
        b"SKU001,STORE001,2026-12-07,5,50.00\n"
        b"SKU001,STORE001,2026-12-08,-3,30.00\n"
    )

    response = client.post(
        "/api/v1/sales/import",
        data={
            "file": (BytesIO(csv_content), "sales.csv"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["rows_loaded"] == 1
    assert result["rows_rejected"] == 1
    assert len(result["reasons"]) == 1
    assert "negative units" in result["reasons"][0].lower()

    record = database.session.execute(
        database.select(SalesWeekly)
    ).scalar_one()

    assert record.units == 5
    assert record.net_sales == Decimal("50.00")