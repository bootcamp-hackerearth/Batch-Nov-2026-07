
from flask import Blueprint, jsonify

from app.models import (
    SKU,
    Store,
    SalesDaily,
    SalesWeekly,
    Forecast,
    ForecastRun,
    ReplenishmentRec
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/api/v1/dashboard/summary", methods=["GET"])
def get_dashboard_summary():

    latest_run = (
        ForecastRun.query
        .filter_by(status="completed")
        .order_by(
            ForecastRun.created_at.desc(),
            ForecastRun.run_id.desc()
        )
        .first()
    )

    forecast_count = 0

    if latest_run:
        forecast_count = Forecast.query.filter_by(
            run_id=latest_run.run_id
        ).count()

    return jsonify({
        "total_skus": SKU.query.count(),

        "active_skus": SKU.query.filter_by(
            is_discontinued=False
        ).count(),

        "total_stores": Store.query.count(),

        "total_daily_sales": SalesDaily.query.count(),

        "total_weekly_sales": SalesWeekly.query.count(),

        "total_forecast_runs": ForecastRun.query.count(),

        "completed_forecast_runs": ForecastRun.query.filter_by(
            status="completed"
        ).count(),

        "latest_forecast_count": forecast_count,

        "total_recommendations": ReplenishmentRec.query.count(),

        "pending_recommendations": ReplenishmentRec.query.filter_by(
            status="pending"
        ).count(),

        "approved_recommendations": ReplenishmentRec.query.filter_by(
            status="approved"
        ).count(),

        "auto_approved_recommendations": ReplenishmentRec.query.filter_by(
            status="auto_approved"
        ).count(),

        "rejected_recommendations": ReplenishmentRec.query.filter_by(
            status="rejected"
        ).count(),

        "latest_forecast_run": {
            "run_id": latest_run.run_id,
            "status": latest_run.status,
            "horizon_weeks": latest_run.horizon_weeks,
            "created_at": (
                latest_run.created_at.isoformat()
                if latest_run.created_at else None
            )
        } if latest_run else None

    }), 200
