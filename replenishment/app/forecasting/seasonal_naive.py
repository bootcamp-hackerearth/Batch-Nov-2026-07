from datetime import timedelta

import pandas as pd


def seasonal_naive_forecast(history, horizon=8, as_of=None):
    if horizon < 1 or horizon > 52:
        raise ValueError("Horizon must be between 1 and 52")

    data = history.copy()
    data["week_start"] = pd.to_datetime(data["week_start"])
    last_week = pd.Timestamp(as_of) if as_of is not None else data["week_start"].max()

    results = []

    for (sku_id, store_id), group in data.groupby(
        ["sku_id", "store_id"]
    ):
        group = group.sort_values("week_start")

        if group["week_start"].duplicated().any():
            raise ValueError("Duplicate historical weeks")

        if len(group) < 52:
            continue

        sales = dict(zip(
            group["week_start"],
            group["units"]
        ))


        for step in range(1, horizon + 1):
            forecast_week = last_week + timedelta(weeks=step)

            reference_week = (
                forecast_week - timedelta(weeks=52)
            )

            recent = [forecast_week - timedelta(weeks=i) for i in range(1, 5)]
            prior = [week - timedelta(weeks=52) for week in recent]
            ratio = 1.0
            if all(week in sales for week in recent + prior):
                denominator = sum(float(sales[week]) for week in prior)
                if denominator > 0:
                    ratio = sum(float(sales[week]) for week in recent) / denominator

            units = round(max(0, float(sales.get(reference_week, 0)) * ratio), 2)
            # Use predictions only for future weeks, not actual holdout values.
            sales[forecast_week] = units

            results.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "week_start": forecast_week,
                "units": units,
                "model": "seasonal_naive"
            })

    return pd.DataFrame(
        results,
        columns=[
            "sku_id", "store_id", "week_start",
            "units", "model"
        ]
    )