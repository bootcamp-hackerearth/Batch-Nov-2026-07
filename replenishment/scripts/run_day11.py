"""Day 11 demo: F-06 recommendations and the F-07 approval workflow on the sample data.

Run from the replenishment folder:  python -m scripts.run_day11
"""
import logging
from datetime import timedelta
from pathlib import Path

from app.accuracy.report import build_report
from app.approval.workflow import ApprovalWorkflow, InMemoryRecommendationStore, WorkflowError
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_inventory, load_promotions, load_skus
from app.models.runner import run_forecast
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
    forecasts = run_forecast(weekly_units, sku_category, promotions, holidays, accepted)
    models = sorted({model for _units, model in forecasts.values()})
    print(f"forecast: {len(forecasts)} rows from {', '.join(models)}")

    origin = max(w for (_s, _st, w) in weekly_units) + timedelta(weeks=1)
    planner = ReplenishmentPlanner(skus, load_inventory(DATA / "inventory_sample.csv"),
                                   sales.daily, origin)
    orders = planner.plan(forecast_totals(forecasts))
    print(f"{len(orders)} recommendations needed, {len(planner.skipped)} skipped")

    workflow = ApprovalWorkflow(InMemoryRecommendationStore())
    recs = [workflow.submit(o.sku_id, o.store_id, o.decision) for o in orders]
    for r in recs:
        print(f"  {r.sku_id} {r.store_id} qty={r.order_qty:>5} value={r.order_value:>10} {r.status}")
    counts = {s: sum(1 for r in recs if r.status == s) for s in ("auto_approved", "pending")}
    print("status counts:", counts)

    pending = workflow.list_by_status("pending")
    if len(pending) >= 2:
        done = workflow.decide(pending[0].rec_id, "approve", "cm_priya")
        print(f"approved {done.sku_id}/{done.store_id} -> {done.status}")
        done = workflow.decide(pending[1].rec_id, "reject", "cm_priya", "Over budget this month")
        print(f"rejected {done.sku_id}/{done.store_id} -> {done.status}")
        for label, args in [
            ("reject without reason (T-08)", (pending[-1].rec_id, "reject", "cm_priya", "")),
            ("approve an approved rec (T-09)", (pending[0].rec_id, "approve", "cm_priya")),
            ("unknown id", ("00000000-0000-0000-0000-000000000000", "approve", "cm_priya")),
        ]:
            try:
                workflow.decide(*args)
            except WorkflowError as exc:
                print(f"  {label}: HTTP {exc.status_code} {type(exc).__name__}: {exc}")
        print("still pending:", len(workflow.list_by_status("pending")))


if __name__ == "__main__":
    main()