
import io
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from app import create_app
from app.extensions import db
from app.models import SKU, Store, SalesWeekly, Forecast
from app.services import generate_forecasts


# T-01: Negative units rejected
def test_negative_units_rejected():
    app = create_app()

    csv_content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        "SKU001,STORE001,2026-12-07,-5,500\n"
    )

    with app.test_client() as client:
        response = client.post(
            "/api/v1/sales/import",
            data={
                "file": (
                    io.BytesIO(csv_content.encode("utf-8")),
                    "sales.csv"
                )
            },
            content_type="multipart/form-data"
        )

    assert response.status_code == 200

    result = response.get_json()

    assert result["rows_loaded"] == 0
    assert len(result["rejected_rows"]) == 1
    assert result["rejected_rows"][0]["reason"] == "negative units"


# T-07: New product flag
def test_new_product_flag():
    app = create_app()

    with app.app_context():
        suffix = uuid4().hex[:8]

        new_sku_id = f"NEW{suffix}"
        peer_sku_id = f"PEER{suffix}"
        store_id = f"STORE{suffix}"

        today = datetime.today().date()
        current_week = today - timedelta(days=today.weekday())

        try:
            db.session.add_all([
                SKU(
                    sku_id=new_sku_id,
                    category="T07_TEST",
                    case_pack=1,
                    moq=0,
                    lead_time_days=5,
                    unit_cost=Decimal("10.00")
                ),
                SKU(
                    sku_id=peer_sku_id,
                    category="T07_TEST",
                    case_pack=1,
                    moq=0,
                    lead_time_days=5,
                    unit_cost=Decimal("10.00")
                ),
                Store(
                    store_id=store_id,
                    format="test",
                    region="test"
                )
            ])
            db.session.commit()

            # New SKU: 5 weeks of sales history
            for week in range(5, 0, -1):
                db.session.add(
                    SalesWeekly(
                        sku_id=new_sku_id,
                        store_id=store_id,
                        week_start=current_week - timedelta(weeks=week),
                        units=5,
                        net_sales=Decimal("50.00"),
                        promo_flag=False,
                        holiday_flag=False
                    )
                )

            # Peer SKU: 8 weeks of sales history
            for week in range(8, 0, -1):
                db.session.add(
                    SalesWeekly(
                        sku_id=peer_sku_id,
                        store_id=store_id,
                        week_start=current_week - timedelta(weeks=week),
                        units=10,
                        net_sales=Decimal("100.00"),
                        promo_flag=False,
                        holiday_flag=False
                    )
                )

            db.session.commit()

            generate_forecasts()

            forecasts = Forecast.query.filter_by(
                sku_id=new_sku_id,
                store_id=store_id
            ).all()

            # Category average = (5*5 + 8*10) / 13
            # Provisional forecast = category average * 0.8
            expected_units = Decimal("6.46")

            assert len(forecasts) == 8
            assert all(row.provisional is True for row in forecasts)
            assert all(row.units == expected_units for row in forecasts)

       
        finally:
            test_sku_ids = [new_sku_id, peer_sku_id]

            Forecast.query.filter(
                Forecast.sku_id.in_(test_sku_ids)
            ).delete(synchronize_session=False)

            SalesWeekly.query.filter(
                SalesWeekly.sku_id.in_(test_sku_ids)
            ).delete(synchronize_session=False)

            SKU.query.filter(
                SKU.sku_id.in_(test_sku_ids)
            ).delete(synchronize_session=False)

            Store.query.filter_by(
                store_id=store_id
            ).delete(synchronize_session=False)

            db.session.commit()
