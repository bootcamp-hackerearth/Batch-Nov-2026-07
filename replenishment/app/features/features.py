
import pandas as pd


def add_lag_1w(weekly_sales):
    weekly_sales = weekly_sales.copy()

    weekly_sales = weekly_sales.sort_values(
        ["sku_id", "store_id", "week_start"]
    )

    weekly_sales["lag_1w"] = (
        weekly_sales
        .groupby(["sku_id", "store_id"])["units"]
        .shift(1)
        .fillna(0)
    )

    return weekly_sales


def add_lag_4w(weekly_sales):
    weekly_sales = weekly_sales.copy()

    weekly_sales = weekly_sales.sort_values(
        ["sku_id", "store_id", "week_start"]
    )

    weekly_sales["lag_4w"] = (
        weekly_sales
        .groupby(["sku_id", "store_id"])["units"]
        .shift(4)
        .fillna(0)
    )

    return weekly_sales

def add_lag_52w(weekly_sales):
    weekly_sales = weekly_sales.copy()

    weekly_sales = weekly_sales.sort_values(
        ["sku_id", "store_id", "week_start"]
    )

    weekly_sales["lag_52w"] = (
        weekly_sales
        .groupby(["sku_id", "store_id"])["units"]
        .shift(52)
        .fillna(0)
    )

    return weekly_sales


def add_rolling_mean_4w(weekly_sales):
    weekly_sales = weekly_sales.copy()

    weekly_sales = weekly_sales.sort_values(
        ["sku_id", "store_id", "week_start"]
    )

    weekly_sales["rolling_mean_4w"] = (
        weekly_sales
        .groupby(["sku_id", "store_id"])["units"]
        .transform(
            lambda x: x.shift(1).rolling(
                window=4,
                min_periods=1
            ).mean()
        )
        .fillna(0)
    )

    return weekly_sales



def add_week_of_year(weekly_sales):
    weekly_sales = weekly_sales.copy()

    weekly_sales["week_of_year"] = (
        weekly_sales["week_start"]
        .dt.isocalendar()
        .week
        .astype(int)
    )

    return weekly_sales
