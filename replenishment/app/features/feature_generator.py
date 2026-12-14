from datetime import timedelta
from collections import defaultdict

from app.extensions import db

from app.models.sales_weekly import SalesWeekly
from app.models.sales_features import SalesFeatures
from app.models.promotion import Promotion
from app.models.holiday import Holiday

def get_sales_records():
    """Fetch all weekly sales records from the database."""

    sales_records = (
        SalesWeekly.query
        .order_by(
            SalesWeekly.sku_id,
            SalesWeekly.store_id,
            SalesWeekly.week_start
        )
        .all()
    )

    return sales_records
def group_sales_records(sales_records):
    """Group sales records by SKU and store."""

    grouped_sales = defaultdict(list)

    for record in sales_records:
        key = (record.sku_id, record.store_id)

        grouped_sales[key].append(record)

    return grouped_sales
def calculate_lag_features(record, sales_lookup):
    """Calculate sales from previous 1, 4 and 52 weeks."""

    lag_1w_date = record.week_start - timedelta(weeks=1)
    lag_4w_date = record.week_start - timedelta(weeks=4)
    lag_52w_date = record.week_start - timedelta(weeks=52)

    lag_1w = sales_lookup.get(lag_1w_date, 0)
    lag_4w = sales_lookup.get(lag_4w_date, 0)
    lag_52w = sales_lookup.get(lag_52w_date, 0)

    return lag_1w, lag_4w, lag_52w

def create_sales_lookup(group_records):
    """Create a dictionary containing week dates and sales units."""

    sales_lookup = {}

    for record in group_records:
        sales_lookup[record.week_start] = record.units

    return sales_lookup

def calculate_rolling_mean(record, sales_lookup):
    """Calculate average sales over the previous four weeks."""

    total_units = 0

    for week in range(1, 5):
        previous_week = record.week_start - timedelta(weeks=week)

        units = sales_lookup.get(previous_week, 0)

        total_units += units

    rolling_mean = total_units / 4

    return rolling_mean

def calculate_promo_flag(record, promotions):
    """Check whether a promotion covers at least 3 days of the week."""

    week_start = record.week_start
    week_end = week_start + timedelta(days=6)

    for promotion in promotions:

        if (
            promotion.sku_id == record.sku_id
            and promotion.store_id == record.store_id
        ):
            overlap_start = max(week_start, promotion.start_date)
            overlap_end = min(week_end, promotion.end_date)

            overlap_days = (overlap_end - overlap_start).days + 1

            if overlap_days >= 3:
                return True

    return False

def calculate_holiday_flag(record, holidays):
    """Check whether a holiday occurs during the sales week."""

    week_start = record.week_start
    week_end = week_start + timedelta(days=6)

    for holiday in holidays:
        if week_start <= holiday.holiday_date <= week_end:
            return True

    return False

def generate_features():
    """Generate features for all weekly sales records."""

    sales_records = get_sales_records()

    grouped_sales = group_sales_records(sales_records)

    promotions = Promotion.query.all()
    holidays = Holiday.query.all()

    feature_count = 0

    for group_records in grouped_sales.values():

        sales_lookup = create_sales_lookup(group_records)

        for record in group_records:

            lag_1w, lag_4w, lag_52w = calculate_lag_features(
                record, sales_lookup
            )

            rolling_mean = calculate_rolling_mean(
                record, sales_lookup
            )

            promo_flag = calculate_promo_flag(
                record, promotions
            )

            holiday_flag = calculate_holiday_flag(
                record, holidays
            )

            feature = SalesFeatures(
                sku_id=record.sku_id,
                store_id=record.store_id,
                week_start=record.week_start,
                lag_1w=lag_1w,
                lag_4w=lag_4w,
                lag_52w=lag_52w,
                rolling_mean_4w=rolling_mean,
                week_of_year=record.week_start.isocalendar()[1],
                promo_flag=promo_flag,
                holiday_flag=holiday_flag
            )

            db.session.merge(feature)

            feature_count += 1

    db.session.commit()

    return feature_count