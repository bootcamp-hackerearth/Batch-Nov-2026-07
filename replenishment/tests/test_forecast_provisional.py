
from datetime import date, timedelta
from uuid import uuid4
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import SKU, Store, SalesWeekly, Forecast
from app.services import generate_forecasts


def test_forecast_is_provisional_with_fewer_than_8_weeks():
    app = create_app()

    with app.app_context():
        suffix = uuid4().hex[:8]
        sku_id = f"TEST_SKU_{suffix}"
        store_id = f"TEST_STORE_{suffix}"
        category = f"TEST_CATEGORY_{suffix}"

        try:
            sku = SKU(
                sku_id=sku_id,
                category=category,
                case_pack=1,
                moq=0,
                lead_time_days=5,
                unit_cost=Decimal("10.00")
            )

            store = Store(
                store_id=store_id,
                format="test",
                region="test"
            )

            db.session.add_all([sku, store])
            db.session.flush()

            current_week = date.today() - timedelta(
                days=date.today().weekday()
            )

            for week_number, units in enumerate([10, 20, 30, 40, 50], start=1):
                db.session.add(
                    SalesWeekly(
                        sku_id=sku_id,
                        store_id=store_id,
                        week_start=current_week - timedelta(
                            weeks=week_number
                        ),
                        units=units,
                        net_sales=Decimal(str(units * 10)),
                        promo_flag=False,
                        holiday_flag=False
                    )
                )

            db.session.commit()

            run_id, total = generate_forecasts(horizon_weeks=8)

            forecasts = Forecast.query.filter_by(
                run_id=run_id,
                sku_id=sku_id,
                store_id=store_id
            ).all()

            assert total >= 8
            assert len(forecasts) == 8
            assert all(row.provisional is True for row in forecasts)

            # Average = 30; provisional forecast = 30 * 0.8 = 24
            assert all(row.units == Decimal("24.00") for row in forecasts)

        finally:
            Forecast.query.filter_by(sku_id=sku_id).delete(
                synchronize_session=False
            )
            SalesWeekly.query.filter_by(sku_id=sku_id).delete(
                synchronize_session=False
            )
            SKU.query.filter_by(sku_id=sku_id).delete(
                synchronize_session=False
            )
            Store.query.filter_by(store_id=store_id).delete(
                synchronize_session=False
            )
            db.session.commit()
