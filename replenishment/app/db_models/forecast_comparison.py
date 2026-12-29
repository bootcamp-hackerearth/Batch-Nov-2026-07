from app.extensions import db


class ForecastComparison(db.Model):

    __tablename__ = "forecast_comparison"

    run_id = db.Column(
        db.String(36),
        db.ForeignKey(
            "forecast_run.run_id",
            ondelete="CASCADE"
        ),
        primary_key=True
    )

    sku_id = db.Column(
        db.String(50),
        db.ForeignKey("sku.sku_id"),
        primary_key=True
    )

    store_id = db.Column(
        db.String(50),
        db.ForeignKey("store.store_id"),
        primary_key=True
    )

    week_start = db.Column(
        db.Date,
        primary_key=True
    )

    category = db.Column(
        db.String(100),
        nullable=False
    )

    actual_units = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    baseline_units = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    model_units = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    selected_model = db.Column(
        db.String(30),
        nullable=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "actual_units >= 0",
            name="ck_comparison_actual"
        ),
        db.CheckConstraint(
            "baseline_units >= 0",
            name="ck_comparison_baseline"
        ),
        db.CheckConstraint(
            "model_units >= 0",
            name="ck_comparison_model"
        ),
        db.CheckConstraint(
            "selected_model IN "
            "('seasonal_naive', 'lightgbm')",
            name="ck_comparison_selected"
        ),
    )

    def to_dict(self):
        actual = float(self.actual_units)
        baseline = float(self.baseline_units)
        model = float(self.model_units)

        selected = (
            model
            if self.selected_model == "lightgbm"
            else baseline
        )

        absolute_error = abs(actual - selected)

        error_pct = (
            round(absolute_error / actual * 100, 2)
            if actual > 0
            else None
        )

        return {
            "sku_id": self.sku_id,
            "store_id": self.store_id,
            "category": self.category,
            "week_start": self.week_start.isoformat(),
            "actual_units": actual,
            "baseline_units": baseline,
            "model_units": model,
            "selected_model": self.selected_model,
            "selected_units": selected,
            "absolute_error": round(absolute_error, 2),
            "error_pct": error_pct
        }