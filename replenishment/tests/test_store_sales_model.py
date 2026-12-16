from datetime import date
from decimal import Decimal

import pytest

from sqlalchemy.exc import IntegrityError

from app.db import Sku, Store, SalesWeekly


def test_store_creation(sqlite_session):
    store = Store(
        store_id="STORE001",
        format="flagship",
        region="South"
    )

    sqlite_session.add(store)
    sqlite_session.commit()

    result = sqlite_session.get(Store, "STORE001")

    assert result is not None
    assert result.format == "flagship"
    assert result.region == "South"


def test_sales_weekly_creation(sqlite_session):
    sku = Sku(
        sku_id="SKU001",
        category="Beverages",
        case_pack=6,
        moq=12,
        lead_time_days=5,
        unit_cost=Decimal("45.50")
    )

    store = Store(
        store_id="STORE001",
        format="standard",
        region="South"
    )

    sqlite_session.add_all([sku, store])
    sqlite_session.commit()

    sales = SalesWeekly(
        sku_id="SKU001",
        store_id="STORE001",
        week_start=date(2026, 12, 7),
        units=100,
        net_sales=Decimal("4550.00"),
        promo_flag=False,
        holiday_flag=False
    )

    sqlite_session.add(sales)
    sqlite_session.commit()

    result = sqlite_session.get(
        SalesWeekly,
        ("SKU001", "STORE001", date(2026, 12, 7))
    )

    assert result is not None
    assert result.units == 100
    assert result.net_sales == Decimal("4550.00")


def test_negative_units_rejected(sqlite_session):
    sku = Sku(
        sku_id="SKU001",
        category="Beverages",
        case_pack=6,
        moq=12,
        lead_time_days=5,
        unit_cost=Decimal("45.50")
    )

    store = Store(
        store_id="STORE001",
        format="standard",
        region="South"
    )

    sqlite_session.add_all([sku, store])
    sqlite_session.commit()

    sales = SalesWeekly(
        sku_id="SKU001",
        store_id="STORE001",
        week_start=date(2026, 12, 7),
        units=-5,
        net_sales=Decimal("100.00"),
        promo_flag=False,
        holiday_flag=False
    )

    sqlite_session.add(sales)

    with pytest.raises(IntegrityError):
        sqlite_session.commit()