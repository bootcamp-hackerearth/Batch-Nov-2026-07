from replenishment.app.ingest.importer import import_sales
from replenishment.app.ingest.importer import aggregate_weekly_sales

def test_import_sales_success():
    file_path = "replenishment/data/sample/sales.csv"

    sales = import_sales(file_path)

    assert len(sales) == 8
    assert "sku_id" in sales.columns
    assert "store_id" in sales.columns
    assert "sale_date" in sales.columns
    assert "units" in sales.columns
    assert "net_sales" in sales.columns

import pandas as pd
import pytest


def test_import_sales_missing_column(tmp_path):
    file_path = tmp_path / "invalid_sales.csv"

    data = {
        "sku_id": ["PR001"],
        "store_id": ["ST001"],
        "sale_date": ["2026-11-02"],
        "units": [10]
    }

    pd.DataFrame(data).to_csv(file_path, index=False)

    with pytest.raises(ValueError, match="Missing required column"):
        import_sales(file_path)
        
def test_import_sales_invalid_date(tmp_path):
    file_path = tmp_path / "invalid_date.csv"

    data = {
        "sku_id": ["PR001"],
        "store_id": ["ST001"],
        "sale_date": ["invalid-date"],
        "units": [10],
        "net_sales": [500]
    }

    pd.DataFrame(data).to_csv(file_path, index=False)

    with pytest.raises(ValueError, match="invalid dates"):
        import_sales(file_path)
        
def test_import_sales_missing_values(tmp_path):
    file_path = tmp_path / "missing_values.csv"

    data = {
        "sku_id": ["PR001"],
        "store_id": ["ST001"],
        "sale_date": ["2026-11-02"],
        "units": [None],
        "net_sales": [500]
    }

    pd.DataFrame(data).to_csv(file_path, index=False)

    with pytest.raises(ValueError, match="missing values"):
        import_sales(file_path)
        
def test_import_sales_non_numeric_values(tmp_path):
    file_path = tmp_path / "non_numeric.csv"

    data = {
        "sku_id": ["PR001"],
        "store_id": ["ST001"],
        "sale_date": ["2026-11-02"],
        "units": ["abc"],
        "net_sales": [500]
    }

    pd.DataFrame(data).to_csv(file_path, index=False)

    with pytest.raises(ValueError, match="non-numeric values"):
        import_sales(file_path)
        
def test_aggregate_weekly_sales():
    sales = import_sales("replenishment/data/sample/sales.csv")

    weekly_sales = aggregate_weekly_sales(sales)

    assert len(weekly_sales) == 5

    result = weekly_sales[
        (weekly_sales["sku_id"] == "PR001") &
        (weekly_sales["store_id"] == "ST001")
    ]

    assert result.iloc[0]["units"] == 30
    assert result.iloc[0]["net_sales"] == 1500
    
def test_import_sales_negative_units(tmp_path):
    file_path = tmp_path / "negative_units.csv"

    data = {
        "sku_id": ["PR001"],
        "store_id": ["ST001"],
        "sale_date": ["2026-11-02"],
        "units": [-5],
        "net_sales": [500]
    }

    pd.DataFrame(data).to_csv(file_path, index=False)

    with pytest.raises(ValueError, match="negative units"):
        import_sales(file_path)
        
def test_import_sales_returns_feed(tmp_path):
    file_path = tmp_path / "returns.csv"

    data = {
        "sku_id": ["PR001"],
        "store_id": ["ST001"],
        "sale_date": ["2026-11-02"],
        "units": [-5],
        "net_sales": [500]
    }

    pd.DataFrame(data).to_csv(file_path, index=False)

    returns = import_sales(file_path, is_returns_feed=True)

    assert len(returns) == 1
    assert returns.iloc[0]["units"] == -5