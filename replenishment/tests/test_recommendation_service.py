import pytest

from app.services.recommendation_service import (
    calculate_daily_demand_variation,
    calculate_order_quantity,
    calculate_safety_stock,
    determine_recommendation_status,
)
from decimal import Decimal

@pytest.mark.parametrize(
    "sigma_daily, lead_time_days, expected",
    [
        (4, 5, 14.76),
        (2, 4, 6.6),
        (0, 5, 0),
    ],
)
def test_calculate_safety_stock(
    sigma_daily,
    lead_time_days,
    expected,
):
    assert calculate_safety_stock(sigma_daily, lead_time_days) == expected


@pytest.mark.parametrize(
    "raw_quantity, moq, case_pack, expected",
    [
        (23, 0, 6, 24),
        (23, 25, 6, 30),
        (24, 0, 6, 24),
        (12, 0, 4, 12),
    ],
)
def test_calculate_order_quantity(
    raw_quantity,
    moq,
    case_pack,
    expected,
):
    assert calculate_order_quantity(raw_quantity, moq, case_pack) == expected

def test_calculate_daily_demand_variation(monkeypatch):
    """Calculate standard deviation using 56 days, including zero-sales days."""

    from datetime import date, timedelta

    from app import create_app
    from app.db.models import SalesDaily, Sku, Store
    from app.extensions import database

    monkeypatch.setenv("DATABASE_URL", "sqlite://")

    app = create_app()
    app.config["TESTING"] = True

    with app.app_context():
        database.create_all()

        sku = Sku(
            sku_id="SKU001",
            category="Grocery",
            case_pack=6,
            moq=0,
            lead_time_days=5,
            unit_cost=Decimal("10.00"),
        )

        store = Store(
            store_id="STORE001",
            format="Supermarket",
            region="South",
        )

        database.session.add_all([sku, store])
        database.session.commit()

        end_date = date(2026, 12, 17)
        start_date = end_date - timedelta(days=55)

        records = [
            SalesDaily(
                sku_id="SKU001",
                store_id="STORE001",
                sale_date=start_date,
                units=10,
                net_sales=Decimal("100.00"),
            ),
            SalesDaily(
                sku_id="SKU001",
                store_id="STORE001",
                sale_date=start_date + timedelta(days=1),
                units=20,
                net_sales=Decimal("200.00"),
            ),
        ]

        database.session.add_all(records)
        database.session.commit()

        result = calculate_daily_demand_variation(
            "SKU001",
            "STORE001",
            end_date,
        )

        expected = round((500 / 56 - (30 / 56) ** 2) ** 0.5, 2)

        assert result == expected

        database.session.remove()
        database.drop_all()



def test_approval_threshold_boundary():
    """An order worth exactly ₹50,000 should be auto-approved."""

    status = determine_recommendation_status(Decimal("50000.00"))

    assert status == "auto_approved"

def test_approval_threshold_above():
    """An order worth more than ₹50,000 should remain pending."""

    status = determine_recommendation_status(Decimal("50000.01"))

    assert status == "pending"