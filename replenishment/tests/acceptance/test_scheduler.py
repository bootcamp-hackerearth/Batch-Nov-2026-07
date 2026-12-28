
from datetime import date, datetime
from decimal import Decimal

from app.extensions import db
from app.models import (
    InventoryStock,
    ReplenishmentRec,
    SalesDaily,
    SalesWeekly
)

from app.scheduler import jobs
from app.scheduler.scheduler import create_scheduler

from test_sales_import import sales_client, upload_csv
from test_replenishment_pipeline import replenishment_app


def test_incremental_sales_import(sales_client):
    header = "sku_id,store_id,sale_date,units,net_sales\n"

    monday = header + (
        "TEST001,TESTS001,2026-12-14,10,500\n"
    )

    tuesday = header + (
        "TEST001,TESTS001,2026-12-15,20,1000\n"
    )

    assert upload_csv(sales_client, monday).status_code == 200
    assert upload_csv(sales_client, tuesday).status_code == 200
    assert upload_csv(sales_client, tuesday).status_code == 200

    weekly = db.session.get(
        SalesWeekly,
        ("TEST001", "TESTS001", date(2026, 12, 14))
    )

    assert weekly.units == 30
    assert weekly.net_sales == Decimal("1500.00")

    corrected_monday = header + (
        "TEST001,TESTS001,2026-12-14,15,750\n"
    )

    assert upload_csv(
        sales_client, corrected_monday
    ).status_code == 200

    db.session.expire_all()

    assert weekly.units == 35
    assert weekly.net_sales == Decimal("1750.00")

    tuesday_record = db.session.get(
        SalesDaily,
        ("TEST001", "TESTS001", date(2026, 12, 15))
    )

    assert tuesday_record.units == 20


def test_scheduler_registration(replenishment_app):
    app, _, _, _ = replenishment_app

    scheduler = create_scheduler(app)

    forecast_job = scheduler.get_job("weekly_forecast")
    replenishment_job = scheduler.get_job(
        "daily_replenishment"
    )

    assert forecast_job is not None
    assert replenishment_job is not None

    assert str(scheduler.timezone) == "Asia/Kolkata"

    assert forecast_job.max_instances == 1
    assert replenishment_job.max_instances == 1

    assert str(forecast_job.trigger) == (
        "cron[day_of_week='sun', hour='2', minute='0']"
    )

    assert str(replenishment_job.trigger) == (
        "cron[hour='6', minute='0']"
    )



def test_scheduled_replenishment(replenishment_app, monkeypatch):
    app, sku_id, store_id, _ = replenishment_app

    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = datetime(2027, 1, 4, 6, 0, 0)
            return tz.localize(value) if tz else value

    monkeypatch.setattr(jobs, "datetime", FixedDatetime)

    try:
        stock = InventoryStock(
            sku_id=sku_id,
            store_id=store_id,
            on_hand=0,
            on_order=0,
            updated_at=datetime(2027, 1, 4, 5, 30)
        )

        db.session.add(stock)
        db.session.commit()

        class TestInventory:
            class query:
                @staticmethod
                def all():
                    return [
                        db.session.get(
                            InventoryStock,
                            (sku_id, store_id)
                        )
                    ]

        monkeypatch.setattr(
            jobs, "InventoryStock", TestInventory
        )

        first_result = jobs.run_replenishment_job(app)

        assert first_result["generated"] == 1
        assert first_result["failed"] == 0

        # Start a fresh transaction to see committed records.
        db.session.rollback()

        records = ReplenishmentRec.query.filter_by(
            sku_id=sku_id,
            store_id=store_id
        )

        assert records.count() == 1
        assert records.first().order_qty == 570
        assert records.first().status == "pending"

        db.session.rollback()

        second_result = jobs.run_replenishment_job(app)

        assert second_result["generated"] == 0
        assert second_result["skipped"] == 1
        assert second_result["failed"] == 0

        db.session.rollback()

        assert ReplenishmentRec.query.filter_by(
            sku_id=sku_id,
            store_id=store_id
        ).count() == 1

    finally:
        db.session.rollback()

        InventoryStock.query.filter_by(
            sku_id=sku_id,
            store_id=store_id
        ).delete()

        db.session.commit()

