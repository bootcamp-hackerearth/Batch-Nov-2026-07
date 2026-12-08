
from collections import defaultdict
from datetime import timedelta
from statistics import pstdev


def calculate_sigma_daily(sales):
    """
    Calculate daily demand standard deviation for each SKU-store
    using the latest 56 calendar days.
    """

    grouped_sales = defaultdict(dict)

    # Group daily sales by SKU and store
    for record in sales:
        key = (record["sku_id"], record["store_id"])
        sale_date = record["sale_date"]

        grouped_sales[key][sale_date] = (
            grouped_sales[key].get(sale_date, 0)
            + record["units"]
        )

    sigma_values = {}

    for key, daily_sales in grouped_sales.items():

        latest_date = max(daily_sales)
        start_date = latest_date - timedelta(days=55)

        # Include all 56 calendar days, including zero-sales days
        daily_units = [
            daily_sales.get(start_date + timedelta(days=i), 0)
            for i in range(56)
        ]

        sigma_values[key] = pstdev(daily_units)

    return sigma_values
