
from io import BytesIO
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app import create_app
from app.extensions import db
from app.models import SKU, Store, SalesDaily, SalesWeekly


@pytest.fixture
def sales_client():
    app = create_app()

    with app.app_context():

        assert db.engine.url.database == "replenishment_schema_test"

        if not db.session.get(SKU, "TEST001"):
            db.session.add(
                SKU(
                    sku_id="TEST001",
                    category="Grocery",
                    case_pack=6,
                    moq=0,
                    lead_time_days=5,
                    unit_cost=50.00
                )
            )

        if not db.session.get(Store, "TESTS001"):
            db.session.add(
                Store(
                    store_id="TESTS001",
                    format="standard",
                    region="South"
                )
            )

        db.session.commit()

        try:
            yield app.test_client()

        finally:
            db.session.rollback()

            for week_start in [
                date(2026, 12, 7),
                date(2026, 12, 14)
            ]:
                SalesDaily.query.filter(
                    SalesDaily.sku_id == "TEST001",
                    SalesDaily.store_id == "TESTS001",
                    SalesDaily.sale_date >= week_start,
                    SalesDaily.sale_date <
                    week_start + timedelta(days=7)
                ).delete(synchronize_session=False)

                SalesWeekly.query.filter_by(
                    sku_id="TEST001",
                    store_id="TESTS001",
                    week_start=week_start
                ).delete()

            db.session.commit()


def upload_csv(client, content):
    return client.post(
        "/api/v1/sales/import",
        data={
            "file": (
                BytesIO(content.encode("utf-8")),
                "sales.csv"
            )
        },
        content_type="multipart/form-data"
    )


def test_negative_units_are_rejected(sales_client):
    content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "TEST001,TESTS001,2026-12-07,-3,150\n"
    )

    response = upload_csv(sales_client, content)
    result = response.get_json()

    assert response.status_code == 200
    assert result["rows_loaded"] == 0
    assert result["rows_rejected"] == 1
    assert "negative units" in result["reasons"][0].lower()


def test_weekly_aggregation(sales_client):
    content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "TEST001,TESTS001,2026-12-14,10,500\n"
        "TEST001,TESTS001,2026-12-16,20,1000\n"
    )

    response = upload_csv(sales_client, content)

    assert response.status_code == 200
    assert response.get_json()["rows_loaded"] == 2

    record = db.session.get(
        SalesWeekly,
        ("TEST001", "TESTS001", date(2026, 12, 14))
    )

    assert record.units == 30
    assert record.net_sales == Decimal("1500.00")


def test_daily_aggregation(sales_client):
    content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "TEST001,TESTS001,2026-12-14,10,500\n"
        "TEST001,TESTS001,2026-12-14,5,250\n"
        "TEST001,TESTS001,2026-12-16,20,1000\n"
    )

    response = upload_csv(sales_client, content)

    assert response.status_code == 200
    assert response.get_json()["rows_loaded"] == 3

    first_day = db.session.get(
        SalesDaily,
        ("TEST001", "TESTS001", date(2026, 12, 14))
    )

    second_day = db.session.get(
        SalesDaily,
        ("TEST001", "TESTS001", date(2026, 12, 16))
    )

    weekly_record = db.session.get(
        SalesWeekly,
        ("TEST001", "TESTS001", date(2026, 12, 14))
    )

    assert first_day.units == 15
    assert first_day.net_sales == Decimal("750.00")

    assert second_day.units == 20
    assert second_day.net_sales == Decimal("1000.00")

    assert weekly_record.units == 35
    assert weekly_record.net_sales == Decimal("1750.00")


def test_repeated_upload(sales_client):
    content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "TEST001,TESTS001,2026-12-14,10,500\n"
    )

    assert upload_csv(sales_client, content).status_code == 200
    assert upload_csv(sales_client, content).status_code == 200

    weekly_record = db.session.get(
        SalesWeekly,
        ("TEST001", "TESTS001", date(2026, 12, 14))
    )

    daily_record = db.session.get(
        SalesDaily,
        ("TEST001", "TESTS001", date(2026, 12, 14))
    )

    assert weekly_record.units == 10
    assert daily_record.units == 10


def test_missing_csv_column(sales_client):
    content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "TEST001,TESTS001,2026-12-14,10\n"
    )

    response = upload_csv(sales_client, content)

    assert response.status_code == 200
    assert response.get_json()["rows_rejected"] == 1


def test_invalid_net_sales(sales_client):
    content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "TEST001,TESTS001,2026-12-14,10,NaN\n"
        "TEST001,TESTS001,2026-12-14,10,Infinity\n"
    )

    response = upload_csv(sales_client, content)

    assert response.status_code == 200
    assert response.get_json()["rows_rejected"] == 2


def test_invalid_csv_headers(sales_client):
    content = "sku_id,units\nTEST001,10\n"

    response = upload_csv(sales_client, content)

    assert response.status_code == 400


def test_invalid_csv_encoding(sales_client):
    response = sales_client.post(
        "/api/v1/sales/import",
        data={
            "file": (
                BytesIO(b"\xff\xfe\xff"),
                "invalid.csv"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 400
