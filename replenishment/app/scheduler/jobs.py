
import uuid
from datetime import datetime, timedelta

import pytz

from app.extensions import db
from app.models import (
    ForecastRun,
    SalesWeekly,
    SalesDaily,
    InventoryStock,
    ReplenishmentRec,
    SKU
)
from app.forecasting.pipeline import execute_forecast_run
from app.services.replenishment import (
    generate_replenishment,
    get_latest_forecasts
)


def run_forecast_job(app):
    with app.app_context():
        app.logger.info("Scheduled forecast job started")

        try:
            active_run = ForecastRun.query.filter(
                ForecastRun.status.in_(["queued", "running"])
            ).first()

            if active_run:
                app.logger.warning("Forecast already in progress")
                return

            if SalesWeekly.query.first() is None:
                app.logger.warning("No sales history available")
                return

            run_id = str(uuid.uuid4())

            run = ForecastRun(
                run_id=run_id,
                status="queued",
                horizon_weeks=app.config[
                    "FORECAST_HORIZON_WEEKS"
                ]
            )

            db.session.add(run)
            db.session.commit()

            execute_forecast_run(run_id)

            app.logger.info(
                "Scheduled forecast completed: %s",
                run_id
            )

        except Exception:
            db.session.rollback()
            app.logger.exception("Scheduled forecast failed")
            raise


def run_replenishment_job(app):
    with app.app_context():
        timezone = pytz.timezone(app.config["TIMEZONE"])
        today = datetime.now(timezone).date()
        yesterday = today - timedelta(days=1)

        generated = 0
        skipped = 0
        failed = 0

        app.logger.info("Scheduled replenishment job started")

        inventory_records = InventoryStock.query.all()

        for stock in inventory_records:
            sku_id = stock.sku_id
            store_id = stock.store_id

            try:
                sku = db.session.get(SKU, sku_id)

                if sku is None or sku.is_discontinued:
                    skipped += 1
                    continue

                if stock.updated_at.date() != today:
                    skipped += 1
                    app.logger.info(
                        "Skipped %s/%s: outdated inventory",
                        sku_id, store_id
                    )
                    continue

                latest_sales = db.session.get(
                    SalesDaily,
                    (sku_id, store_id, yesterday)
                )

                if latest_sales is None:
                    skipped += 1
                    app.logger.info(
                        "Skipped %s/%s: daily sales unavailable",
                        sku_id, store_id
                    )
                    continue

                existing = ReplenishmentRec.query.filter(
                    ReplenishmentRec.sku_id == sku_id,
                    ReplenishmentRec.store_id == store_id,
                    ReplenishmentRec.status.in_([
                        "pending",
                        "approved",
                        "auto_approved"
                    ])
                ).first()

                if existing:
                    skipped += 1
                    app.logger.info(
                        "Skipped %s/%s: existing recommendation",
                        sku_id, store_id
                    )
                    continue

                forecasts = get_latest_forecasts(
                    sku_id, store_id
                )

                forecast_start = forecasts[0].week_start

                if not (
                    forecast_start <= today
                    < forecast_start + timedelta(days=7)
                ):
                    skipped += 1
                    app.logger.info(
                        "Skipped %s/%s: forecast not current",
                        sku_id, store_id
                    )
                    continue

                result = generate_replenishment(
                    sku_id=sku_id,
                    store_id=store_id,
                    on_hand=stock.on_hand,
                    on_order=stock.on_order
                )

                if result is None:
                    skipped += 1
                else:
                    generated += 1

            except (ValueError, LookupError) as error:
                db.session.rollback()
                skipped += 1

                app.logger.warning(
                    "Skipped %s/%s: %s",
                    sku_id, store_id, error
                )

            except Exception:
                db.session.rollback()
                failed += 1

                app.logger.exception(
                    "Replenishment failed for %s/%s",
                    sku_id, store_id
                )

        summary = {
            "generated": generated,
            "skipped": skipped,
            "failed": failed
        }

        app.logger.info(
            "Scheduled replenishment completed: %s",
            summary
        )

        return summary
