from io import BytesIO

from app import create_app
from app.extensions import db
from app.models import SKU, Store, SalesWeekly


def test_negative_units_are_rejected():

    app = create_app()
    client = app.test_client()

    with app.app_context():

        # Ensure test master records exist
        if not SKU.query.filter_by(sku_id="TEST001").first():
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

        if not Store.query.filter_by(store_id="TESTS001").first():
            db.session.add(
                Store(
                    store_id="TESTS001",
                    format="standard",
                    region="South"
                )
            )

        db.session.commit()

        csv_content = (
            "sku_id,store_id,sale_date,units,net_sales\n"
            "TEST001,TESTS001,2026-12-07,-3,150\n"
        )

        response = client.post(
            "/api/v1/sales/import",
            data={
                "file": (
                    BytesIO(csv_content.encode("utf-8")),
                    "negative_sales.csv"
                )
            },
            content_type="multipart/form-data"
        )

        result = response.get_json()

        assert response.status_code == 200
        assert result["rows_loaded"] == 0
        assert result["rows_rejected"] == 1
        assert "negative units" in result["reasons"][0].lower()
        

from datetime import date
from decimal import Decimal

import pytest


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

        yield app.test_client()

        db.session.rollback()

        SalesWeekly.query.filter_by(
            sku_id="TEST001",
            store_id="TESTS001",
            week_start=date(2026, 12, 14)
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


def test_repeated_upload(sales_client):
    content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "TEST001,TESTS001,2026-12-14,10,500\n"
    )

    assert upload_csv(sales_client, content).status_code == 200
    assert upload_csv(sales_client, content).status_code == 200

    record = db.session.get(
        SalesWeekly,
        ("TEST001", "TESTS001", date(2026, 12, 14))
    )

    assert record.units == 10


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
