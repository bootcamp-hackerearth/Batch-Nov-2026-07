
from abc import ABC, abstractmethod


# Abstraction
class ForecastBase(ABC):

    @abstractmethod
    def calculate_demand(self, sales, product_id):
        pass


# Polymorphism - Normal forecast
class NormalForecast(ForecastBase):

    def calculate_demand(self, sales, product_id):
        daily_average = calculate_average_sales(sales, product_id)
        return round(daily_average * 7)


# Polymorphism - Seasonal forecast
class SeasonalForecast(ForecastBase):

    def calculate_demand(self, sales, product_id):
        daily_average = calculate_average_sales(sales, product_id)
        return round(daily_average * 7 * 1.3)


# Existing function - unchanged
def calculate_average_sales(sales, product_id):
    total_sales = 0
    total_days = 0

    for sale in sales:
        if sale["product_id"] == product_id:
            total_sales += sale["quantity_sold"]
            total_days += 1

    if total_days == 0:
        return 0

    average_sales = total_sales / total_days
    return average_sales


def forecast_demand(sales, product_id, forecast_days=7):
    daily_average = calculate_average_sales(sales, product_id)
    predicted_demand = daily_average * forecast_days

    return round(predicted_demand)
