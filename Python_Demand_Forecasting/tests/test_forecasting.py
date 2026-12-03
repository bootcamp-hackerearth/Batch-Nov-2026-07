
import pytest

from app.forecasting import calculate_average_demand


@pytest.fixture
def sample_sales():
    return [
        {
            "product_id": "P101",
            "sale_date": "2026-11-01",
            "units_sold": "20"
        },
        {
            "product_id": "P101",
            "sale_date": "2026-11-02",
            "units_sold": "30"
        },
        {
            "product_id": "P102",
            "sale_date": "2026-11-01",
            "units_sold": "40"
        }
    ]


def test_calculate_average_demand(sample_sales, monkeypatch):
    monkeypatch.setattr(
        "app.forecasting.load_sales",
        lambda: sample_sales
    )

    result = calculate_average_demand()

    assert result["P101"] == 25.0
    assert result["P102"] == 40.0

from app.closures import create_demand_adjuster


@pytest.mark.parametrize(
    "demand, percentage, expected",
    [
        (100, 10, 110),
        (200, 20, 240),
        (300, 15, 345),
        (50, 0, 50),
    ]
)
def test_demand_adjuster(demand, percentage, expected):
    adjuster = create_demand_adjuster(percentage)

    result = adjuster(demand)

    assert result == expected
