from datetime import date
from io import BytesIO

import pytest

from app.extensions import db
from app.db_models import (
    SKU, Store, SalesDaily, SalesWeekly,
    Promotion, Holiday
)
from app.ingest.importer import import_sales_csv


@pytest.fixture
def master_data(app):
    db.session.add(SKU(
        sku_id="P001",
        product_name="Colgate Toothpaste",
        category="Personal Care",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=65
    ))

    db.session.add(Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    ))

    db.session.commit()


def upload(rows):
    header = "sku_id,store_id,sale_date,units,net_sales\n"

    return import_sales_csv(
        BytesIO((header + rows).encode("utf-8"))
    )


def test_daily_import(master_data):
    result = upload("P001,S001,2026-12-21,20,1500\n")

    assert result["rows_loaded"] == 1
    assert SalesDaily.query.count() == 1
    assert SalesWeekly.query.first().units == 20


def test_additional_day(master_data):
    upload("P001,S001,2026-12-21,20,1500\n")
    upload("P001,S001,2026-12-22,30,2250\n")

    assert SalesDaily.query.count() == 2
    assert SalesWeekly.query.first().units == 50


def test_repeat_import(master_data):
    rows = "P001,S001,2026-12-21,20,1500\n"

    upload(rows)
    upload(rows)

    assert SalesDaily.query.count() == 1
    assert SalesWeekly.query.first().units == 20


def test_daily_correction(master_data):
    upload("P001,S001,2026-12-21,20,1500\n")
    upload("P001,S001,2026-12-21,25,1875\n")

    assert SalesDaily.query.count() == 1
    assert SalesWeekly.query.first().units == 25


def test_duplicate_csv_row(master_data):
    result = upload(
        "P001,S001,2026-12-21,20,1500\n"
        "P001,S001,2026-12-21,20,1500\n"
    )

    assert result["rows_loaded"] == 1
    assert result["rows_rejected"] == 1
    assert SalesWeekly.query.first().units == 20


def test_invalid_daily_sales(master_data):
    result = upload("P001,S001,2026-12-21,-5,100\n")

    assert result["rows_rejected"] == 1
    assert SalesDaily.query.count() == 0


def test_calendar_flags(master_data):
    db.session.add(Holiday(
        holiday_date=date(2026, 12, 25),
        name="Christmas"
    ))

    db.session.add(Promotion(
        sku_id="P001",
        store_id="S001",
        name="Christmas Sale",
        start_date=date(2026, 12, 21),
        end_date=date(2026, 12, 27)
    ))

    db.session.commit()

    upload("P001,S001,2026-12-25,30,2250\n")

    weekly = SalesWeekly.query.first()

    assert weekly.promo_flag is True
    assert weekly.holiday_flag is True


def test_promotion_three_day_boundary(master_data):
    first = Promotion(sku_id="P001", store_id="S001", name="Two days",
                      start_date=date(2026, 12, 21), end_date=date(2026, 12, 22))
    db.session.add(first)
    db.session.commit()
    upload("P001,S001,2026-12-21,20,1500\n")
    assert SalesWeekly.query.one().promo_flag is False
    db.session.add(Promotion(sku_id="P001", store_id="S001", name="Third day",
                             start_date=date(2026, 12, 23), end_date=date(2026, 12, 23)))
    db.session.commit()
    upload("P001,S001,2026-12-23,20,1500\n")
    assert SalesWeekly.query.one().promo_flag is True
