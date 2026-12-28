from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.db_models import (
    SKU, Store, SalesDaily,
    Inventory, Promotion, Holiday
)

@pytest.fixture
def master_data(app):
    db.session.add(SKU(
        sku_id="P001",
        category="Snacks",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=50
    ))

    db.session.add(Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    ))

    db.session.commit()


def test_daily_sales(master_data):
    sale = SalesDaily(
        sku_id="P001",
        store_id="S001",
        sale_date=date(2026, 12, 21),
        units=20,
        net_sales=1200
    )

    db.session.add(sale)
    db.session.commit()

    assert SalesDaily.query.count() == 1
    assert sale.units == 20


def test_inventory(master_data):
    inventory = Inventory(
        sku_id="P001",
        store_id="S001",
        on_hand=100,
        on_order=50
    )

    db.session.add(inventory)
    db.session.commit()

    assert inventory.on_hand + inventory.on_order == 150


def test_promotion(master_data):
    promotion = Promotion(
        sku_id="P001",
        store_id="S001",
        name="Festival Discount",
        start_date=date(2026, 12, 21),
        end_date=date(2026, 12, 27)
    )

    db.session.add(promotion)
    db.session.commit()

    assert Promotion.query.count() == 1


def test_holiday(app):
    holiday = Holiday(
        holiday_date=date(2026, 12, 25),
        name="Christmas"
    )

    db.session.add(holiday)
    db.session.commit()

    assert Holiday.query.count() == 1


def test_negative_sales(master_data):
    db.session.add(SalesDaily(
        sku_id="P001",
        store_id="S001",
        sale_date=date(2026, 12, 21),
        units=-10,
        net_sales=100
    ))

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_negative_inventory(master_data):
    db.session.add(Inventory(
        sku_id="P001",
        store_id="S001",
        on_hand=-10,
        on_order=0
    ))

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_invalid_promotion_dates(master_data):
    db.session.add(Promotion(
        sku_id="P001",
        store_id="S001",
        name="Invalid Promotion",
        start_date=date(2026, 12, 27),
        end_date=date(2026, 12, 21)
    ))

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()