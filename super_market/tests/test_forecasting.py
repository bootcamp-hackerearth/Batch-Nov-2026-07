from app.forecasting import calculate_average_sales, forecast_demand


def test_calculate_average_sales():
    sales = [
        {"product_id": "P001", "quantity_sold": 20},
        {"product_id": "P001", "quantity_sold": 30},
        {"product_id": "P002", "quantity_sold": 10}
    ]

    assert calculate_average_sales(sales, "P001") == 25


def test_forecast_demand():
    sales = [
        {"product_id": "P001", "quantity_sold": 20},
        {"product_id": "P001", "quantity_sold": 30}
    ]

    assert forecast_demand(sales, "P001") == 175


def test_no_sales():
    assert calculate_average_sales([], "P001") == 0