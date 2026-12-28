from datetime import timedelta

import pandas as pd


def seasonal_naive_forecast(history, horizon=8):
    if horizon < 1 or horizon > 52:
        raise ValueError("Horizon must be between 1 and 52")

    data = history.copy()
    data["week_start"] = pd.to_datetime(data["week_start"])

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

        last_week = group["week_start"].max()

        for step in range(1, horizon + 1):
            forecast_week = last_week + timedelta(weeks=step)

            reference_week = (
                forecast_week - timedelta(weeks=52)
            )

            if reference_week not in sales:
                raise ValueError(
                    f"Missing seasonal history for "
                    f"{sku_id}/{store_id}"
                )

            results.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "week_start": forecast_week,
                "units": int(sales[reference_week]),
                "model": "seasonal_naive"
            })

    return pd.DataFrame(
        results,
        columns=[
            "sku_id", "store_id", "week_start",
            "units", "model"
        ]
    )