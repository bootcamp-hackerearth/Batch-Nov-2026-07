from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.db_models import SKU, Store, SalesWeekly

@pytest.fixture
def master_data(app):
    product = SKU(
        sku_id="P001",
        category="Grocery",
        case_pack=10,
        moq=20,
        lead_time_days=5,
        unit_cost=60.00
    )

    store = Store(
        store_id="S001",
        format="flagship",
        region="Coimbatore"
    )

    db.session.add_all([product, store])
    db.session.commit()

    return product, store

def create_sample_sale():
    return SalesWeekly(
        sku_id="P001",
        store_id="S001",
        week_start=date(2026, 12, 7),
        units=165,
        net_sales=11550.00,
        promo_flag=False,
        holiday_flag=False
    )

def test_create_weekly_sale(master_data):
    sale = create_sample_sale()

    db.session.add(sale)
    db.session.commit()

    saved_sale = db.session.get(
        SalesWeekly,
        ("P001", "S001", date(2026, 12, 7))
    )

    assert saved_sale is not None
    assert saved_sale.units == 165

def test_weekly_sale_to_dict(master_data):
    sale = create_sample_sale()

    result = sale.to_dict()

    assert result["sku_id"] == "P001"
    assert result["week_start"] == "2026-12-07"
    assert result["units"] == 165

def test_weekly_sale_relationships(master_data):
    product, store = master_data

    sale = create_sample_sale()

    db.session.add(sale)
    db.session.commit()

    assert sale.sku.category == "Grocery"
    assert sale.store.region == "Coimbatore"

    assert sale in product.weekly_sales
    assert sale in store.weekly_sales

def test_negative_units(master_data):
    sale = create_sample_sale()
    sale.units = -3

    db.session.add(sale)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()

def test_zero_units(master_data):
    sale = create_sample_sale()
    sale.units = 0
    sale.net_sales = 0

    db.session.add(sale)
    db.session.commit()

    assert sale.units == 0

def test_invalid_week_start(master_data):
    sale = create_sample_sale()

    with pytest.raises(
        ValueError,
        match="Week start must be a Monday"
    ):
        sale.week_start = date(2026, 12, 8)

def test_duplicate_weekly_sale(master_data):
    sale1 = create_sample_sale()

    db.session.add(sale1)
    db.session.commit()
    db.session.expunge(sale1)

    sale2 = create_sample_sale()

    db.session.add(sale2)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()

@pytest.mark.parametrize(
    "field, value",
    [
        ("sku_id", "P999"),
        ("store_id", "S999")
    ]
)
def test_invalid_foreign_keys(
    master_data, field, value
):
    sale = create_sample_sale()

    setattr(sale, field, value)

    db.session.add(sale)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()

def test_different_sales_weeks(master_data):
    sale1 = create_sample_sale()

    sale2 = create_sample_sale()
    sale2.week_start = date(2026, 12, 14)

    db.session.add_all([sale1, sale2])
    db.session.commit()

    assert SalesWeekly.query.count() == 2