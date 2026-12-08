
import pytest

from datetime import date

from app.importer import (
    import_sales_history,
    aggregate_weekly
)


def test_import_sales_history(tmp_path):

    file = tmp_path / "sales.csv"

    file.write_text(
        "sku_id,store_id,sale_date,units,net_sales\n"
        "P101,S001,2026-11-02,20,1310\n"
        "P101,S001,2026-11-03,-3,-196.50\n"
    )

    sales, rejected = import_sales_history(file)

    assert len(sales) == 1
    assert len(rejected) == 1

    assert sales[0]["sku_id"] == "P101"
    assert sales[0]["units"] == 20

    assert rejected[0]["reason"] == "negative units"


def test_weekly_aggregation():

    sales = [
        {
            "sku_id": "P101",
            "store_id": "S001",
            "sale_date": date(2026, 11, 2),
            "units": 20,
            "net_sales": 1310.0
        },
        {
            "sku_id": "P101",
            "store_id": "S001",
            "sale_date": date(2026, 11, 3),
            "units": 25,
            "net_sales": 1637.5
        }
    ]

    result = aggregate_weekly(sales)

    assert len(result) == 1
    assert result[0]["units"] == 45
    assert result[0]["net_sales"] == 2947.5
    assert result[0]["week_start"] == date(2026, 11, 2)


def test_missing_required_columns(tmp_path):

    file = tmp_path / "invalid.csv"

    file.write_text(
        "sku_id,sale_date,units\n"
        "P101,2026-11-02,20\n"
    )

    with pytest.raises(ValueError, match="Missing required columns"):
        import_sales_history(file)
