"""The work the scheduled jobs do: retrain and forecast (weekly), recommendations (daily)."""
import logging
from datetime import timedelta
from pathlib import Path
from typing import Dict, Optional, Set, Tuple

from app.accuracy.report import build_report
from app.approval.workflow import ApprovalWorkflow, InMemoryRecommendationStore
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_inventory, load_promotions, load_skus
from app.models.new_product import provisional_series
from app.models.runner import run_forecast_all
from app.replenish.planner import ReplenishmentPlanner, forecast_totals
from app.replenish.rule_checks import ReplenishmentRuleError, verify_order

logger = logging.getLogger(__name__)


class NoForecastAvailable(Exception):
    """Recommendations need a forecast, and the weekly retrain has not produced one yet."""


class ReplenishmentPipeline:
    """Holds the latest forecast in memory. A database will replace this later."""

    def __init__(self, data_dir="data/sample", model_dir: Optional[str] = "models_store"):
        self._data = Path(data_dir)
        self._model_dir = model_dir
        self._forecasts: Optional[dict] = None
        self._ordered: Set[Tuple[str, str]] = set()
        self.accuracy: Dict[str, dict] = {}
        self.workflow = ApprovalWorkflow(InMemoryRecommendationStore())

    def retrain_and_forecast(self) -> str:
        """Weekly job (F-10): accuracy report, per-category models, 8-week forecast."""
        sales = import_sales(self._data / "sales_sample.csv")
        weekly_units = {key: totals[0] for key, totals in sales.weekly.items()}
        skus = {s.sku_id: s for s in load_skus(self._data / "sku_master.csv")}
        sku_category = {sku_id: s.category for sku_id, s in skus.items()}
        promotions = load_promotions(self._data / "promotions_sample.csv")
        holidays = load_holidays(self._data / "holidays_sample.csv")

        self.accuracy = build_report(weekly_units, sku_category, promotions, holidays)
        accepted = {category: r["accepted"] for category, r in self.accuracy.items()}
        self._forecasts = run_forecast_all(weekly_units, sku_category, promotions, holidays,
                                           accepted, model_dir=self._model_dir)
        self._ordered = set()                       # a new forecast starts a new ordering round
        using_model = sorted(c for c, ok in accepted.items() if ok)
        return f"{len(self._forecasts)} forecast rows; LightGBM used for {using_model or 'no category'}"

    def generate_recommendations(self) -> str:
        """Daily job (F-10): turn the latest forecast into recommendations, rules enforced."""
        if self._forecasts is None:
            raise NoForecastAvailable("no forecast yet; the weekly retrain has not run")
        sales = import_sales(self._data / "sales_sample.csv")
        skus = {s.sku_id: s for s in load_skus(self._data / "sku_master.csv")}
        origin = max(w for (_s, _st, w) in sales.weekly) + timedelta(weeks=1)
        planner = ReplenishmentPlanner(skus, load_inventory(self._data / "inventory_sample.csv"),
                                       sales.daily, origin)
        orders = planner.plan(forecast_totals(self._forecasts), provisional_series(self._forecasts))

        created = pending = already = violations = 0
        for order in orders:
            key = (order.sku_id, order.store_id)
            if key in self._ordered:
                already += 1                        # one recommendation per SKU-store per forecast
                continue
            try:
                verify_order(order, skus[order.sku_id])          # R-01, R-02, R-03
            except ReplenishmentRuleError as exc:
                violations += 1
                logger.error("recommendation rejected: %s", exc)
                continue
            rec = self.workflow.submit(order.sku_id, order.store_id, order.decision, order.drivers)
            self._ordered.add(key)
            created += 1
            pending += rec.status == "pending"
        return (f"{created} recommendations ({pending} pending approval), "
                f"{already} already ordered, {violations} rule violations, "
                f"{len(planner.skipped)} skipped (no inventory data)")
