import pandas as pd

from app.extensions import db
from app.db_models import SalesWeekly


FEATURE_COLUMNS = [
    "lag_1",
    "lag_4",
    "lag_52",
    "rolling_mean_4",
    "week_of_year",
    "promo_flag",
    "holiday_flag"
]

GROUP_COLUMNS = ["sku_id", "store_id"]


def load_weekly_sales():
    query = db.select(
        SalesWeekly.sku_id,
        SalesWeekly.store_id,
        SalesWeekly.week_start,
        SalesWeekly.units,
        SalesWeekly.promo_flag,
        SalesWeekly.holiday_flag
    )

    return pd.read_sql(query, db.engine)


def build_features(data):
    df = data.copy()

    df["week_start"] = pd.to_datetime(df["week_start"])

    if df.duplicated(
        GROUP_COLUMNS + ["week_start"]
    ).any():
        raise ValueError("Duplicate weekly sales records")

    if (df["units"] < 0).any():
        raise ValueError("Negative sales units")

    df = df.sort_values(
        GROUP_COLUMNS + ["week_start"]
    ).reset_index(drop=True)

    grouped = df.groupby(GROUP_COLUMNS)

    gaps = grouped["week_start"].diff().dropna()

    if (gaps != pd.Timedelta(weeks=1)).any():
        raise ValueError("Missing weeks in sales history")

    df["lag_1"] = grouped["units"].shift(1)
    df["lag_4"] = grouped["units"].shift(4)
    df["lag_52"] = grouped["units"].shift(52)

    df["rolling_mean_4"] = grouped["units"].transform(
        lambda values: values.shift(1).rolling(4).mean()
    )

    df["week_of_year"] = (
        df["week_start"].dt.isocalendar().week.astype(int)
    )

    df["promo_flag"] = df["promo_flag"].astype(int)
    df["holiday_flag"] = df["holiday_flag"].astype(int)

    return df


def prepare_training_data(data):
    features = build_features(data)

    return features.dropna(
        subset=FEATURE_COLUMNS
    ).reset_index(drop=True)