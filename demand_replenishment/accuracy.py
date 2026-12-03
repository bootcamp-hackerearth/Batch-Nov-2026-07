from data import select_product
from forecast import BasicForecast
from utils import show_heading


# Calculate Mean Absolute Error
def calculate_mae(actual: list[int],
                  predicted: list[float]) -> float:

    if not actual or len(actual) != len(predicted):
        raise ValueError(
            "Actual and predicted values must have equal lengths."
        )

    errors = [
        abs(a - p)
        for a, p in zip(actual, predicted)
    ]

    return sum(errors) / len(errors)


# Evaluate forecasting accuracy
@show_heading("FORECAST ACCURACY EVALUATION")
def evaluate_forecast():

    product = select_product()

    if product is None:
        return

    sales = product["sales"]

    if len(sales) < 7:
        print("At least seven days of sales data are required.")
        return

    # Split historical sales into training and testing data
    training_sales = sales[:-3]
    actual_sales = sales[-3:]

    forecast = BasicForecast(training_sales)

    predicted_demand = forecast.predict()

    predicted_sales = [
        predicted_demand for sale in actual_sales
    ]

    try:
        mae = calculate_mae(
            actual_sales, predicted_sales
        )

        print(f"\nProduct: {product['name']}")
        print(f"Training sales: {training_sales}")
        print(f"Testing sales: {actual_sales}")
        print(f"Predicted daily demand: {predicted_demand:.2f} units")

        print("\nFORECAST COMPARISON")
        print("-" * 50)

        print(
            f"{'Day':<12}"
            f"{'Actual':<12}"
            f"{'Predicted':<12}"
            f"{'Error':<12}"
        )

        for day, (actual, predicted) in enumerate(
            zip(actual_sales, predicted_sales), start=1
        ):

            error = abs(actual - predicted)

            print(
                f"{day:<12}"
                f"{actual:<12}"
                f"{predicted:<12.2f}"
                f"{error:<12.2f}"
            )

        print("-" * 50)

        print(f"Mean Absolute Error: {mae:.2f} units/day")
        print(f"Average prediction error: {mae:.2f} units")
        print("Lower MAE indicates a better forecast.")

    except ValueError as error:
        print(f"Unable to evaluate forecast: {error}")