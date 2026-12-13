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