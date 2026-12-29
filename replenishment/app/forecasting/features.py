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

    # Calendar-based lookups avoid treating missing weeks as adjacent weeks.
    index_columns = GROUP_COLUMNS + ["week_start"]
    sales = df.set_index(index_columns)["units"]

    def lag(weeks):
        keys = df[index_columns].copy()
        keys["week_start"] -= pd.Timedelta(weeks=weeks)
        return sales.reindex(
            pd.MultiIndex.from_frame(keys), fill_value=0
        ).to_numpy(dtype=float)

    lags = {weeks: lag(weeks) for weeks in (1, 2, 3, 4, 52)}
    df["lag_1"] = lags[1]
    df["lag_4"] = lags[4]
    df["lag_52"] = lags[52]
    df["rolling_mean_4"] = sum(lags[n] for n in range(1, 5)) / 4

    df["week_of_year"] = (
        df["week_start"].dt.isocalendar().week.astype(int)
    )

    df["promo_flag"] = df["promo_flag"].astype(int)
    df["holiday_flag"] = df["holiday_flag"].astype(int)

    return df


def prepare_training_data(data):
    features = build_features(data)
    # New products remain provisional; train on observed targets only.
    counts = features.groupby(GROUP_COLUMNS)["units"].transform("size")
    return features[counts >= 8].reset_index(drop=True)