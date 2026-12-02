import pandas as pd


REQUIRED_COLUMNS = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales"
]


def import_sales(file_path, is_returns_feed=False):

    sales = pd.read_csv(file_path)

    # Check required columns
    for column in REQUIRED_COLUMNS:
        if column not in sales.columns:
            raise ValueError(f"Missing required column: {column}")

    # Convert date column
    sales["sale_date"] = pd.to_datetime(
        sales["sale_date"],
        errors="coerce"
    )

    if sales["sale_date"].isna().any():
        raise ValueError("Sales data contains invalid dates")

    # Check missing values
    if sales[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("Sales data contains missing values")

    # Check numeric values
    sales["units"] = pd.to_numeric(
        sales["units"], errors="coerce"
    )

    sales["net_sales"] = pd.to_numeric(
        sales["net_sales"], errors="coerce"
    )

    if sales[["units", "net_sales"]].isna().any().any():
        raise ValueError("Sales data contains non-numeric values")

    
    # Check negative units
    if not is_returns_feed and (sales["units"] < 0).any():
        raise ValueError("Sales data contains negative units")

    if (sales["net_sales"] < 0).any():
        raise ValueError("Sales data contains negative net sales")

    return sales

def aggregate_weekly_sales(sales):

    sales = sales.copy()

    # Find Monday of each week
    sales["week_start"] = (
        sales["sale_date"]
        - pd.to_timedelta(sales["sale_date"].dt.weekday, unit="D")
    )

    # Group daily sales into weekly sales
    weekly_sales = sales.groupby(
        ["sku_id", "store_id", "week_start"],
        as_index=False
    ).agg({
        "units": "sum",
        "net_sales": "sum"
    })

    return weekly_sales