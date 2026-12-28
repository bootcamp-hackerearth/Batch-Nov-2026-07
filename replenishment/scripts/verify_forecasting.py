from time import perf_counter

from app import create_app

from app.forecasting.features import load_weekly_sales

from app.forecasting.seasonal_naive import (
    seasonal_naive_forecast
)

from app.forecasting.lightgbm_model import (
    load_categories,
    load_calendar,
    train_category_models,
    lightgbm_forecast
)


def main():
    app = create_app()

    with app.app_context():
        history = load_weekly_sales()
        categories = load_categories()
        promotions, holidays = load_calendar()

        print("FORECASTING ENGINE VERIFICATION")
        print("-" * 55)

        print(f"Historical records: {len(history):,}")

        baseline = seasonal_naive_forecast(history)

        print(
            f"Seasonal naive forecasts: {len(baseline):,}"
        )

        start = perf_counter()

        models = train_category_models(
            history, categories
        )

        elapsed = perf_counter() - start

        print(f"\nModels trained: {len(models)}")

        for category in sorted(models):
            print(f"  {category}: trained")

        print(f"\nTraining time: {elapsed:.2f} seconds")

        predictions = lightgbm_forecast(
            history,
            models,
            categories,
            promotions,
            holidays
        )

        print(
            f"LightGBM forecasts: {len(predictions):,}"
        )

        comparison = baseline.merge(
            predictions,
            on=["sku_id", "store_id", "week_start"],
            suffixes=("_baseline", "_ml")
        )

        sample = comparison[
            (comparison["sku_id"] == "P021")
            & (comparison["store_id"] == "S001")
        ]

        print("\nColgate Toothpaste - Chennai")

        print(sample[[
            "week_start",
            "units_baseline",
            "units_ml"
        ]].to_string(index=False))

        print(
            "\nNegative predictions:",
            (predictions["units"] < 0).sum()
        )

        print("Forecasting verification completed.")


if __name__ == "__main__":
    main()