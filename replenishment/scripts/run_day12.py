"""Day 12 demo: F-08 drivers and F-09 provisional forecasts on the sample data.

Run from the replenishment folder:  python -m scripts.run_day12
"""
import logging
import uuid
from datetime import timedelta
from pathlib import Path

from app.accuracy.report import build_report
from app.approval.workflow import ApprovalWorkflow, InMemoryRecommendationStore
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_inventory, load_promotions, load_skus
from app.models.new_product import category_averages, provisional_series
from app.models.runner import run_forecast_all, to_forecast_rows
from app.replenish.planner import ReplenishmentPlanner, forecast_totals

logging.basicConfig(level=logging.WARNING, format="%(message)s")
DATA = Path("data/sample")


def main() -> None:
    sales = import_sales(DATA / "sales_sample.csv")
    weekly_units = {key: totals[0] for key, totals in sales.weekly.items()}
    skus = {s.sku_id: s for s in load_skus(DATA / "sku_master.csv")}
    sku_category = {sku_id: s.category for sku_id, s in skus.items()}
    promotions = load_promotions(DATA / "promotions_sample.csv")
    holidays = load_holidays(DATA / "holidays_sample.csv")

    report = build_report(weekly_units, sku_category, promotions, holidays)
    accepted = {category: r["accepted"] for category, r in report.items()}
    forecasts = run_forecast_all(weekly_units, sku_category, promotions, holidays, accepted)

    print("category averages (weekly units per SKU-store):")
    for category, avg in sorted(category_averages(weekly_units, sku_category).items()):
        print(f"  {category:<10} {avg:7.2f}   x 0.8 = {avg * 0.8:7.2f}")

    rows = to_forecast_rows(uuid.uuid4(), forecasts)
    provisional = [r for r in rows if r.provisional]
    print(f"forecast rows: {len(rows)}, provisional: {len(provisional)}")
    for r in provisional[:2]:
        print(f"  {r.sku_id} {r.store_id} {r.week_start} model={r.model} units={r.units} "
              f"provisional={r.provisional}")

    origin = max(w for (_s, _st, w) in weekly_units) + timedelta(weeks=1)
    planner = ReplenishmentPlanner(skus, load_inventory(DATA / "inventory_sample.csv"),
                                   sales.daily, origin)
    orders = planner.plan(forecast_totals(forecasts), provisional_series(forecasts))
    workflow = ApprovalWorkflow(InMemoryRecommendationStore())
    recs = [workflow.submit(o.sku_id, o.store_id, o.decision, o.drivers) for o in orders]
    print(f"{len(recs)} recommendations, {len(planner.skipped)} skipped")
    for reason in planner.skipped:
        print("  skipped", reason)

    for sku_id in ("SKU001", "SKU009"):
        for r in recs:
            if r.sku_id == sku_id:
                print(f"{r.sku_id} {r.store_id} qty={r.order_qty} value={r.order_value} {r.status}")
                for line in r.drivers:
                    print("   -", line)
                break


if __name__ == "__main__":
    main()